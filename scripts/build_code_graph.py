#!/usr/bin/env python3
"""
build_code_graph.py — Living code dependency graph builder.

Scans the repository and builds a spider-web graph of:
  - Files and their import relationships
  - Functions/methods defined in each file
  - API route definitions (Express, Next.js App Router, NestJS, FastAPI, Flask, Gin, Chi, Echo, Fiber)
  - Cross-file function calls (best-effort from static analysis)
  - API calls made (fetch, axios, requests, net/http)

Languages supported: TypeScript, JavaScript, Python, Go

Output: .project/knowledge/code-graph/graph.json
        .project/knowledge/code-graph/meta.json  (stats + build time)

Runs:
  - On orchestrator session start (full scan)
  - After each agent completes (incremental: changed files only)
  - Via mnemo sidecar (triggered by completion report writes)

Usage:
    python3 scripts/build_code_graph.py                    # full scan
    python3 scripts/build_code_graph.py --incremental      # changed files since last build
    python3 scripts/build_code_graph.py --file src/foo.ts  # single file
    python3 scripts/build_code_graph.py --watch            # watch mode (re-scan on change)
"""
import os, sys, re, json, argparse, hashlib, subprocess
from pathlib import Path
from datetime import datetime, timezone
from collections import defaultdict

REPO_ROOT = Path(os.environ.get("PROJECT_REPO_ROOT", "."))
OUTPUT_DIR = REPO_ROOT / ".project/knowledge/code-graph"
GRAPH_FILE = OUTPUT_DIR / "graph.json"
META_FILE  = OUTPUT_DIR / "meta.json"
HASH_FILE  = OUTPUT_DIR / ".file-hashes.json"

# ── What to scan ──────────────────────────────────────────────────────────────
SCAN_EXTENSIONS = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".py", ".go"}
IGNORE_DIRS = {
    "node_modules", ".git", ".next", "dist", "build", "__pycache__",
    ".turbo", "coverage", ".cache", "out", ".project", "vendor",
    # Go-specific
    "testdata", "mocks", "mock", "generated", "gen",
}
IGNORE_FILES = {"*.d.ts", "*.min.js", "*.bundle.js"}
MAX_FILE_SIZE = 500_000  # skip files >500KB

# ── Node types ────────────────────────────────────────────────────────────────
NT_FILE      = "file"
NT_FUNCTION  = "function"
NT_CLASS     = "class"
NT_API_ROUTE = "api_route"
NT_API_CALL  = "api_call"
NT_COMPONENT = "component"

ET_IMPORTS   = "imports"
ET_CALLS     = "calls"
ET_DEFINES   = "defines"
ET_SERVES    = "serves"
ET_HTTP_CALL = "http_call"

# ── Regex patterns ────────────────────────────────────────────────────────────
TS_PATTERNS = {
    "import_from": re.compile(
        r"""(?:import\s+(?:[^'"]+)\s+from\s+['"]([^'"]+)['"]|"""
        r"""require\s*\(\s*['"]([^'"]+)['"]\s*\))"""),
    "export_from": re.compile(r"""export\s+\{[^}]+\}\s+from\s+['"]([^'"]+)['"]"""),
    "function_def": re.compile(
        r"""(?:export\s+)?(?:async\s+)?function\s+(\w+)\s*[(<]|"""
        r"""(?:export\s+)?(?:const|let|var)\s+(\w+)\s*=\s*(?:async\s+)?\(|"""
        r"""(?:export\s+default\s+(?:async\s+)?function\s*(\w+)?)"""),
    "arrow_export": re.compile(
        r"""export\s+(?:const|let)\s+(\w+)\s*=\s*(?:async\s*)?\("""),
    "class_def": re.compile(r"""(?:export\s+)?class\s+(\w+)"""),
    "react_component": re.compile(
        r"""(?:export\s+(?:default\s+)?function|const)\s+([A-Z]\w+)\s*[=(]"""),
    # Express/Fastify/Hono routes
    "express_route": re.compile(
        r"""(?:router|app|server)\s*\.\s*(get|post|put|patch|delete|use)\s*\(\s*['"`]([^'"`]+)['"`]""",
        re.IGNORECASE),
    # Next.js App Router
    "nextjs_route": re.compile(
        r"""export\s+(?:async\s+)?function\s+(GET|POST|PUT|PATCH|DELETE|HEAD)\s*\("""),
    # NestJS decorators
    "nestjs_route": re.compile(
        r"""@(Get|Post|Put|Patch|Delete)\s*\(\s*['"`]?([^'"`)\s]*)['"`]?\s*\)"""),
    # API calls
    "fetch_call": re.compile(
        r"""fetch\s*\(\s*['"`]([^'"`]+)['"`]"""),
    "axios_call": re.compile(
        r"""axios\s*\.\s*(get|post|put|patch|delete)\s*\(\s*['"`]([^'"`]+)['"`]""",
        re.IGNORECASE),
}

PY_PATTERNS = {
    "import_from": re.compile(r"""from\s+([\w.]+)\s+import"""),
    "import":      re.compile(r"""^import\s+([\w.]+)""", re.MULTILINE),
    "function_def": re.compile(r"""^def\s+(\w+)\s*\(""", re.MULTILINE),
    "class_def":    re.compile(r"""^class\s+(\w+)""", re.MULTILINE),
    "flask_route":  re.compile(
        r"""@(?:app|bp|blueprint)\s*\.\s*route\s*\(\s*['"]([^'"]+)['"].*?methods\s*=\s*\[([^\]]+)\]""",
        re.DOTALL),
    "fastapi_route": re.compile(
        r"""@(?:router|app)\s*\.\s*(get|post|put|patch|delete)\s*\(\s*['"]([^'"]+)['"]""",
        re.IGNORECASE),
    "requests_call": re.compile(
        r"""requests\s*\.\s*(get|post|put|patch|delete)\s*\(\s*['"]([^'"]+)['"]""",
        re.IGNORECASE),
    "httpx_call": re.compile(
        r"""(?:httpx|client)\s*\.\s*(get|post|put|patch|delete)\s*\(\s*['"]([^'"]+)['"]""",
        re.IGNORECASE),
}


GO_PATTERNS = {
    # Package declaration
    "package": re.compile(r"""^package\s+(\w+)""", re.MULTILINE),

    # Single-line import: import "pkg" or import alias "pkg"
    "import_single": re.compile(r"""^import\s+(?:\w+\s+)?["']([^"']+)["']""", re.MULTILINE),

    # Multi-line import block: import ( ... )
    "import_block": re.compile(r"""import\s*\(([\s\S]*?)\)"""),
    # Individual line inside import block: optional_alias "pkg/path"
    "import_line": re.compile(r"""(?:(\w+)\s+)?["']([^"']+)["']"""),

    # Function definition (plain and method-with-receiver)
    #   func Name(        func (r *Recv) Name(
    "func_def": re.compile(
        r"""^func\s+(?:\([^)]+\)\s+)?(\w+)\s*\(""", re.MULTILINE),

    # Type definitions: struct and interface
    "type_struct":    re.compile(r"""^type\s+(\w+)\s+struct\b""",    re.MULTILINE),
    "type_interface": re.compile(r"""^type\s+(\w+)\s+interface\b""", re.MULTILINE),

    # HTTP route handlers — net/http standard library
    #   http.HandleFunc("/path", handler)
    #   mux.HandleFunc("/path", handler)
    "http_handle": re.compile(
        r"""(?:http|mux|router|srv|s|h)\s*\.\s*HandleFunc\s*\(\s*["']([^"']+)["']""",
        re.IGNORECASE),

    # Gorilla/Chi/stdlib router: r.Get / r.Post / r.HandleFunc
    "router_method": re.compile(
        r"""(?:r|router|mux|sub)\s*\.\s*(Get|Post|Put|Patch|Delete|HandleFunc|Handle)\s*\(\s*["']([^"']+)["']""",
        re.IGNORECASE),

    # Gin: r.GET / router.POST
    "gin_route": re.compile(
        r"""(?:r|router|engine|g|v\d+|api)\s*\.\s*(GET|POST|PUT|PATCH|DELETE|Any)\s*\(\s*["']([^"']+)["']"""),

    # Echo: e.GET / e.POST
    "echo_route": re.compile(
        r"""(?:e|echo|srv|server)\s*\.\s*(GET|POST|PUT|PATCH|DELETE)\s*\(\s*["']([^"']+)["']"""),

    # Fiber: app.Get / app.Post
    "fiber_route": re.compile(
        r"""(?:app|fiber)\s*\.\s*(Get|Post|Put|Patch|Delete)\s*\(\s*["']([^"']+)["']""",
        re.IGNORECASE),

    # gRPC service registration
    "grpc_register": re.compile(
        r"""Register(\w+)Server\s*\("""),

    # Outbound HTTP calls
    #   http.Get("url") / http.Post("url") / client.Get("url") / client.Do(req)
    "http_call": re.compile(
        r"""(?:http|client|c)\s*\.\s*(Get|Post|Do|Head|Put|Patch|Delete)\s*\(\s*["']([^"']+)["']""",
        re.IGNORECASE),

    # Cross-package function calls: pkgname.FuncName(
    "pkg_call": re.compile(r"""(\w+)\s*\.\s*([A-Z]\w+)\s*\("""),
}


def file_id(path: str) -> str:
    return f"file:{path}"

def fn_id(path: str, name: str) -> str:
    return f"fn:{path}::{name}"

def api_id(method: str, route: str) -> str:
    return f"api:{method.upper()}:{route}"

def short_path(path: Path) -> str:
    try:
        return str(path.relative_to(REPO_ROOT))
    except ValueError:
        return str(path)

def resolve_import(current_file: Path, import_path: str) -> str | None:
    """Resolve a relative import to a file path."""
    if import_path.startswith("."):
        base = current_file.parent / import_path
        for ext in ["", ".ts", ".tsx", ".js", ".jsx", ".mjs", "/index.ts", "/index.js"]:
            candidate = Path(str(base) + ext)
            if candidate.exists():
                return short_path(candidate)
    return None  # external module — skip


def parse_ts_file(path: Path, rel_path: str) -> dict:
    """Parse a TypeScript/JavaScript file. Returns {nodes, edges}."""
    nodes, edges = [], []
    try:
        text = path.read_text(errors="replace")
    except Exception:
        return {"nodes": nodes, "edges": edges}

    fid = file_id(rel_path)
    line_count = text.count("\n") + 1

    # File node
    nodes.append({
        "id": fid, "type": NT_FILE, "label": path.name,
        "path": rel_path, "lines": line_count,
        "ext": path.suffix,
    })

    # Imports
    for m in TS_PATTERNS["import_from"].finditer(text):
        imp = m.group(1) or m.group(2)
        if not imp:
            continue
        resolved = resolve_import(path, imp)
        if resolved:
            edges.append({"source": fid, "target": file_id(resolved), "type": ET_IMPORTS})
        # External package — add as a lightweight node
        elif not imp.startswith("."):
            pkg_id = f"pkg:{imp.split('/')[0]}"
            nodes.append({"id": pkg_id, "type": "package", "label": imp.split("/")[0], "external": True})
            edges.append({"source": fid, "target": pkg_id, "type": ET_IMPORTS})

    for m in TS_PATTERNS["export_from"].finditer(text):
        resolved = resolve_import(path, m.group(1))
        if resolved:
            edges.append({"source": fid, "target": file_id(resolved), "type": ET_IMPORTS})

    # Function / component definitions
    seen_fns = set()
    for pat_name in ("function_def", "arrow_export", "react_component"):
        for m in TS_PATTERNS[pat_name].finditer(text):
            name = next((g for g in m.groups() if g), None)
            if not name or name in seen_fns or name in ("const", "let", "var", "async"):
                continue
            seen_fns.add(name)
            ntype = NT_COMPONENT if re.match(r"^[A-Z]", name) else NT_FUNCTION
            nid = fn_id(rel_path, name)
            nodes.append({"id": nid, "type": ntype, "label": name, "file": rel_path})
            edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    # Class definitions
    for m in TS_PATTERNS["class_def"].finditer(text):
        name = m.group(1)
        nid = fn_id(rel_path, name)
        nodes.append({"id": nid, "type": NT_CLASS, "label": name, "file": rel_path})
        edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    # API routes — Express/Fastify
    for m in TS_PATTERNS["express_route"].finditer(text):
        method, route = m.group(1), m.group(2)
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method.upper()} {route}", "method": method.upper(), "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # Next.js App Router
    for m in TS_PATTERNS["nextjs_route"].finditer(text):
        method = m.group(1)
        # Infer route from file path (app/api/filters/route.ts → /api/filters)
        route = "/" + "/".join(p for p in Path(rel_path).parts[1:] if p not in ("route.ts", "route.js"))
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method} {route}", "method": method, "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # NestJS decorators
    for m in TS_PATTERNS["nestjs_route"].finditer(text):
        method, route = m.group(1), m.group(2) or "/"
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method.upper()} {route}", "method": method.upper(), "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # fetch() and axios calls
    for m in TS_PATTERNS["fetch_call"].finditer(text):
        url = m.group(1)
        if url.startswith("/api") or url.startswith("http"):
            nid = f"call:{url}"
            nodes.append({"id": nid, "type": NT_API_CALL, "label": f"fetch {url}", "url": url})
            edges.append({"source": fid, "target": nid, "type": ET_HTTP_CALL})

    for m in TS_PATTERNS["axios_call"].finditer(text):
        method, url = m.group(1), m.group(2)
        nid = f"call:{method.upper()}:{url}"
        nodes.append({"id": nid, "type": NT_API_CALL, "label": f"axios.{method} {url}", "method": method.upper(), "url": url})
        edges.append({"source": fid, "target": nid, "type": ET_HTTP_CALL})

    return {"nodes": nodes, "edges": edges}


def parse_py_file(path: Path, rel_path: str) -> dict:
    """Parse a Python file."""
    nodes, edges = [], []
    try:
        text = path.read_text(errors="replace")
    except Exception:
        return {"nodes": nodes, "edges": edges}

    fid = file_id(rel_path)
    line_count = text.count("\n") + 1
    nodes.append({"id": fid, "type": NT_FILE, "label": path.name, "path": rel_path, "lines": line_count, "ext": ".py"})

    # Imports
    for m in PY_PATTERNS["import_from"].finditer(text):
        mod = m.group(1).replace(".", "/")
        for ext in [".py", "/__init__.py"]:
            candidate = REPO_ROOT / (mod + ext)
            if candidate.exists():
                edges.append({"source": fid, "target": file_id(short_path(candidate)), "type": ET_IMPORTS})
                break
        else:
            pkg_id = f"pkg:{m.group(1).split('.')[0]}"
            nodes.append({"id": pkg_id, "type": "package", "label": m.group(1).split(".")[0], "external": True})
            edges.append({"source": fid, "target": pkg_id, "type": ET_IMPORTS})

    # Functions and classes
    for m in PY_PATTERNS["function_def"].finditer(text):
        name = m.group(1)
        if name.startswith("_") and not name.startswith("__"):
            continue
        nid = fn_id(rel_path, name)
        nodes.append({"id": nid, "type": NT_FUNCTION, "label": name, "file": rel_path})
        edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    for m in PY_PATTERNS["class_def"].finditer(text):
        name = m.group(1)
        nid = fn_id(rel_path, name)
        nodes.append({"id": nid, "type": NT_CLASS, "label": name, "file": rel_path})
        edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    # Flask routes
    for m in PY_PATTERNS["flask_route"].finditer(text):
        route, methods_raw = m.group(1), m.group(2)
        methods = [x.strip().strip("'\"") for x in methods_raw.split(",")]
        for method in methods:
            nid = api_id(method, route)
            nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method} {route}", "method": method, "route": route})
            edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # FastAPI routes
    for m in PY_PATTERNS["fastapi_route"].finditer(text):
        method, route = m.group(1), m.group(2)
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method.upper()} {route}", "method": method.upper(), "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # HTTP calls
    for m in PY_PATTERNS["requests_call"].finditer(text):
        method, url = m.group(1), m.group(2)
        nid = f"call:{method.upper()}:{url}"
        nodes.append({"id": nid, "type": NT_API_CALL, "label": f"requests.{method} {url}", "url": url})
        edges.append({"source": fid, "target": nid, "type": ET_HTTP_CALL})

    return {"nodes": nodes, "edges": edges}


# ── Go standard library prefixes (skip as external packages) ─────────────────
GO_STDLIB_PREFIXES = {
    "fmt", "os", "io", "net", "net/http", "net/url", "context", "sync",
    "math", "strings", "strconv", "errors", "log", "time", "bytes",
    "bufio", "encoding", "encoding/json", "encoding/xml", "crypto",
    "database/sql", "html/template", "text/template", "path", "path/filepath",
    "runtime", "reflect", "sort", "unicode", "regexp", "testing",
}

def _is_go_stdlib(pkg: str) -> bool:
    return pkg in GO_STDLIB_PREFIXES or not ("/" in pkg and "." in pkg.split("/")[0])

def _go_module_name() -> str | None:
    """Read the module name from go.mod in the repo root."""
    gomod = REPO_ROOT / "go.mod"
    if gomod.exists():
        m = re.search(r"^module\s+(\S+)", gomod.read_text(), re.MULTILINE)
        if m:
            return m.group(1)
    return None

def _resolve_go_import(import_path: str, module_name: str | None) -> str | None:
    """Try to resolve a Go import path to a file path in this repo."""
    if not module_name:
        return None
    if not import_path.startswith(module_name):
        return None
    # Strip the module prefix to get the relative package path
    rel = import_path[len(module_name):].lstrip("/")
    # In Go, package foo lives in dir foo/ — find the first .go file
    pkg_dir = REPO_ROOT / rel
    if pkg_dir.is_dir():
        go_files = list(pkg_dir.glob("*.go"))
        if go_files:
            return short_path(go_files[0])  # representative file for the package
    return None


def parse_go_file(path: Path, rel_path: str) -> dict:
    """Parse a Go source file. Returns {nodes, edges}."""
    nodes, edges = [], []
    try:
        text = path.read_text(errors="replace")
    except Exception:
        return {"nodes": nodes, "edges": edges}

    fid = file_id(rel_path)
    line_count = text.count("\n") + 1
    module_name = _go_module_name()

    # Detect package name
    pkg_match = GO_PATTERNS["package"].search(text)
    pkg_name = pkg_match.group(1) if pkg_match else "main"

    nodes.append({
        "id": fid, "type": NT_FILE, "label": path.name,
        "path": rel_path, "lines": line_count, "ext": ".go",
        "go_package": pkg_name,
    })

    # ── Imports ───────────────────────────────────────────────────────────────
    # Single-line imports
    for m in GO_PATTERNS["import_single"].finditer(text):
        imp = m.group(1)
        if _is_go_stdlib(imp):
            pkg_id = f"pkg:{imp}"
            nodes.append({"id": pkg_id, "type": "package", "label": imp, "external": True})
            edges.append({"source": fid, "target": pkg_id, "type": ET_IMPORTS})
        else:
            resolved = _resolve_go_import(imp, module_name)
            if resolved:
                edges.append({"source": fid, "target": file_id(resolved), "type": ET_IMPORTS})
            else:
                pkg_id = f"pkg:{imp.split('/')[-1]}"
                nodes.append({"id": pkg_id, "type": "package", "label": imp.split("/")[-1], "external": True})
                edges.append({"source": fid, "target": pkg_id, "type": ET_IMPORTS})

    # Multi-line import blocks
    for block_match in GO_PATTERNS["import_block"].finditer(text):
        block = block_match.group(1)
        for m in GO_PATTERNS["import_line"].finditer(block):
            imp = m.group(2)  # group(1) is optional alias, group(2) is path
            if not imp:
                continue
            if _is_go_stdlib(imp):
                pkg_id = f"pkg:{imp}"
                nodes.append({"id": pkg_id, "type": "package", "label": imp.split("/")[-1], "external": True})
                edges.append({"source": fid, "target": pkg_id, "type": ET_IMPORTS})
            else:
                resolved = _resolve_go_import(imp, module_name)
                if resolved:
                    edges.append({"source": fid, "target": file_id(resolved), "type": ET_IMPORTS})
                else:
                    pkg_id = f"pkg:{imp.split('/')[-1]}"
                    nodes.append({"id": pkg_id, "type": "package", "label": imp.split("/")[-1], "external": True})
                    edges.append({"source": fid, "target": pkg_id, "type": ET_IMPORTS})

    # ── Functions ─────────────────────────────────────────────────────────────
    seen_fns = set()
    for m in GO_PATTERNS["func_def"].finditer(text):
        name = m.group(1)
        if name in seen_fns or name in ("init", "main"):
            continue
        seen_fns.add(name)
        nid = fn_id(rel_path, name)
        # Exported functions (capital first letter) are especially important
        ntype = NT_FUNCTION
        nodes.append({"id": nid, "type": ntype, "label": name, "file": rel_path,
                       "exported": name[0].isupper()})
        edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    # ── Structs and Interfaces ────────────────────────────────────────────────
    for m in GO_PATTERNS["type_struct"].finditer(text):
        name = m.group(1)
        nid = fn_id(rel_path, name)
        nodes.append({"id": nid, "type": NT_CLASS, "label": name, "file": rel_path,
                       "go_kind": "struct", "exported": name[0].isupper()})
        edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    for m in GO_PATTERNS["type_interface"].finditer(text):
        name = m.group(1)
        nid = fn_id(rel_path, name)
        nodes.append({"id": nid, "type": NT_CLASS, "label": name, "file": rel_path,
                       "go_kind": "interface", "exported": name[0].isupper()})
        edges.append({"source": fid, "target": nid, "type": ET_DEFINES})

    # ── API Routes ────────────────────────────────────────────────────────────
    # net/http HandleFunc
    for m in GO_PATTERNS["http_handle"].finditer(text):
        route = m.group(1)
        nid = api_id("ANY", route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"ANY {route}", "method": "ANY", "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # Gorilla/Chi router with explicit method
    for m in GO_PATTERNS["router_method"].finditer(text):
        method, route = m.group(1), m.group(2)
        # HandleFunc/Handle → method unknown
        if method.lower() in ("handlefunc", "handle"):
            method = "ANY"
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method.upper()} {route}",
                       "method": method.upper(), "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # Gin routes
    for m in GO_PATTERNS["gin_route"].finditer(text):
        method, route = m.group(1), m.group(2)
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method} {route}",
                       "method": method, "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # Echo routes
    for m in GO_PATTERNS["echo_route"].finditer(text):
        method, route = m.group(1), m.group(2)
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method} {route}",
                       "method": method, "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # Fiber routes
    for m in GO_PATTERNS["fiber_route"].finditer(text):
        method, route = m.group(1), m.group(2)
        nid = api_id(method, route)
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"{method.upper()} {route}",
                       "method": method.upper(), "route": route})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # gRPC service registrations
    for m in GO_PATTERNS["grpc_register"].finditer(text):
        svc = m.group(1)
        nid = f"grpc:{svc}"
        nodes.append({"id": nid, "type": NT_API_ROUTE, "label": f"gRPC {svc}",
                       "method": "GRPC", "route": svc})
        edges.append({"source": nid, "target": fid, "type": ET_SERVES})

    # ── Outbound HTTP calls ───────────────────────────────────────────────────
    for m in GO_PATTERNS["http_call"].finditer(text):
        method, url = m.group(1), m.group(2)
        if url.startswith("http") or url.startswith("/"):
            nid = f"call:{method.upper()}:{url}"
            nodes.append({"id": nid, "type": NT_API_CALL,
                           "label": f"http.{method} {url}", "method": method.upper(), "url": url})
            edges.append({"source": fid, "target": nid, "type": ET_HTTP_CALL})

    # ── Cross-package calls: pkgname.ExportedFunc( ────────────────────────────
    # Only track calls to known internal packages (avoid noise from stdlib)
    seen_calls = set()
    for m in GO_PATTERNS["pkg_call"].finditer(text):
        caller_pkg, called_fn = m.group(1), m.group(2)
        # Skip if it looks like a standard library or common framework call
        if caller_pkg in ("fmt", "os", "log", "http", "json", "err", "t", "c",
                          "ctx", "req", "resp", "w", "r", "db", "tx", "s"):
            continue
        call_key = f"{caller_pkg}.{called_fn}"
        if call_key in seen_calls:
            continue
        seen_calls.add(call_key)
        # Try to find a matching function node in the graph
        # We don't have cross-file resolution yet, so create a soft reference
        target_id = f"fn:{caller_pkg}::{called_fn}"
        edges.append({
            "source": fid, "target": target_id, "type": ET_CALLS,
            "soft": True,  # may not resolve to an existing node
        })

    return {"nodes": nodes, "edges": edges}


def collect_files(root: Path) -> list[Path]:
    files = []
    for p in root.rglob("*"):
        if p.suffix not in SCAN_EXTENSIONS:
            continue
        if any(part in IGNORE_DIRS for part in p.parts):
            continue
        if p.stat().st_size > MAX_FILE_SIZE:
            continue
        if p.name.endswith(".d.ts"):
            continue
        files.append(p)
    return files


def load_hashes() -> dict:
    if HASH_FILE.exists():
        try:
            return json.loads(HASH_FILE.read_text())
        except Exception:
            pass
    return {}


def save_hashes(hashes: dict):
    HASH_FILE.write_text(json.dumps(hashes, indent=2))


def file_hash(path: Path) -> str:
    return hashlib.md5(path.read_bytes()).hexdigest()


def merge_graphs(existing: dict, new_partial: dict, changed_files: set) -> dict:
    """Merge an incremental update into the full graph."""
    # Remove all nodes/edges for changed files
    def is_changed(node_id: str) -> bool:
        for cf in changed_files:
            if cf in node_id:
                return True
        return False

    kept_nodes = [n for n in existing.get("nodes", []) if not is_changed(n["id"])]
    kept_edges = [e for e in existing.get("edges", []) if not is_changed(e["source"]) and not is_changed(e["target"])]

    # Deduplicate merged nodes
    seen_ids = {n["id"] for n in kept_nodes}
    for n in new_partial.get("nodes", []):
        if n["id"] not in seen_ids:
            kept_nodes.append(n)
            seen_ids.add(n["id"])

    seen_edges = {(e["source"], e["target"], e["type"]) for e in kept_edges}
    for e in new_partial.get("edges", []):
        key = (e["source"], e["target"], e["type"])
        if key not in seen_edges:
            kept_edges.append(e)
            seen_edges.add(key)

    return {"nodes": kept_nodes, "edges": kept_edges}


def build_graph(files: list[Path], incremental: bool = False) -> dict:
    hashes = load_hashes()
    new_hashes = {}
    all_nodes, all_edges = [], []
    changed_files = set()
    scanned = 0

    for path in files:
        rel = short_path(path)
        h = file_hash(path)
        new_hashes[rel] = h

        if incremental and hashes.get(rel) == h:
            continue  # unchanged

        changed_files.add(rel)
        scanned += 1

        if path.suffix == ".py":
            result = parse_py_file(path, rel)
        elif path.suffix == ".go":
            result = parse_go_file(path, rel)
        else:
            result = parse_ts_file(path, rel)

        all_nodes.extend(result["nodes"])
        all_edges.extend(result["edges"])

    save_hashes(new_hashes)

    partial = {"nodes": all_nodes, "edges": all_edges}

    if incremental and GRAPH_FILE.exists():
        try:
            existing = json.loads(GRAPH_FILE.read_text())
            merged = merge_graphs(existing, partial, changed_files)
        except Exception:
            merged = partial
    else:
        # Deduplicate
        seen_ids = {}
        deduped_nodes = []
        for n in all_nodes:
            if n["id"] not in seen_ids:
                seen_ids[n["id"]] = n
                deduped_nodes.append(n)
        seen_edges = set()
        deduped_edges = []
        for e in all_edges:
            key = (e["source"], e["target"], e["type"])
            if key not in seen_edges:
                seen_edges.add(key)
                deduped_edges.append(e)
        merged = {"nodes": deduped_nodes, "edges": deduped_edges}

    return merged, scanned, len(changed_files)


def write_output(graph: dict, scanned: int, total_files: int, elapsed: float):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    nodes = graph["nodes"]
    edges = graph["edges"]

    type_counts = defaultdict(int)
    for n in nodes:
        type_counts[n["type"]] += 1

    meta = {
        "built_at": datetime.now(timezone.utc).isoformat(),
        "total_files_in_repo": total_files,
        "files_scanned_this_run": scanned,
        "node_count": len(nodes),
        "edge_count": len(edges),
        "by_type": dict(type_counts),
        "build_time_seconds": round(elapsed, 2),
    }

    graph["meta"] = meta
    GRAPH_FILE.write_text(json.dumps(graph, indent=2))
    META_FILE.write_text(json.dumps(meta, indent=2))

    print(f"  Files scanned : {scanned} (of {total_files} total)")
    print(f"  Nodes         : {len(nodes)} ({', '.join(f'{v} {k}' for k,v in type_counts.items())})")
    print(f"  Edges         : {len(edges)}")
    print(f"  Build time    : {elapsed:.2f}s")
    print(f"  Output        : {GRAPH_FILE}")


def main():
    parser = argparse.ArgumentParser(description="Code dependency graph builder")
    parser.add_argument("--incremental", action="store_true", help="Only re-scan changed files")
    parser.add_argument("--file", help="Scan a single file")
    parser.add_argument("--watch", action="store_true", help="Watch for changes and rebuild")
    parser.add_argument("--root", default=str(REPO_ROOT), help="Repository root")
    args = parser.parse_args()

    import time

    root = Path(args.root)
    print(f"\n[graph] Scanning {root}...")

    if args.file:
        files = [Path(args.file)]
    else:
        files = collect_files(root)
        print(f"[graph] Found {len(files)} source files")

    start = time.time()
    graph, scanned, changed = build_graph(files, incremental=args.incremental)
    elapsed = time.time() - start

    write_output(graph, scanned, len(files), elapsed)
    print(f"[graph] Done ✅\n")

    if args.watch:
        try:
            from watchdog.observers import Observer
            from watchdog.events import FileSystemEventHandler

            class RebuildHandler(FileSystemEventHandler):
                def on_modified(self, event):
                    if Path(event.src_path).suffix in SCAN_EXTENSIONS:
                        if not any(d in event.src_path for d in IGNORE_DIRS):
                            print(f"\n[graph] Change detected: {event.src_path}")
                            files = collect_files(root)
                            t = time.time()
                            g, s, c = build_graph(files, incremental=True)
                            write_output(g, s, len(files), time.time() - t)

            observer = Observer()
            observer.schedule(RebuildHandler(), str(root), recursive=True)
            observer.start()
            print("[graph] Watching for changes (Ctrl+C to stop)...")
            while True:
                time.sleep(1)
        except ImportError:
            print("[graph] watchdog not installed. Run: pip install watchdog --break-system-packages")
        except KeyboardInterrupt:
            observer.stop()


if __name__ == "__main__":
    main()
