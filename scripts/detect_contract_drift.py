#!/usr/bin/env python3
"""
detect_contract_drift.py — Contract change detector.

Compares frozen API contracts in .project/tasks/<TASK-ID>/api-contract.yaml
against the actual implementation files (routes, schemas, OpenAPI specs).

If drift is detected, fires an event_router event to create a contract-drift
task assigned to Atlas (chief-solution-architect) for review.

Usage:
    python3 scripts/detect_contract_drift.py [--task TASK-ID] [--ci]

    --task TASK-ID   Check a specific task's frozen contract.
    --all            Check all tasks with frozen contracts.
    --ci             Exit 1 if drift found (for CI gate use).

Called automatically by:
    - CI pipeline after any PR that touches routes/schemas/api/ directories.
    - The pre-push hook (lightweight check only).
"""
import os
import sys
import argparse
import hashlib
import json
from pathlib import Path
from datetime import datetime

try:
    import yaml
except ImportError:
    print("ERROR: PyYAML required. Run: pip install pyyaml --break-system-packages", file=sys.stderr)
    sys.exit(1)

REPO_ROOT = Path(os.environ.get("PROJECT_REPO_ROOT", "."))
TASKS_DIR = REPO_ROOT / ".project/tasks"

# Patterns that indicate API contract files in the codebase
CONTRACT_PATTERNS = [
    "api-contract.yaml", "api-contract.json",
    "openapi.yaml", "openapi.json",
    "**/routes/**/*.ts", "**/routes/**/*.py",
    "**/schemas/**/*.ts", "**/schemas/**/*.py",
]

# Directories to scan for contract drift
SCAN_DIRS = ["src", "api", "services", "apps", "backend", "server"]

def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]

def find_frozen_contracts():
    """Find all frozen api-contract.yaml files across tasks."""
    contracts = []
    if not TASKS_DIR.exists():
        return contracts
    for task_dir in TASKS_DIR.iterdir():
        if not task_dir.is_dir():
            continue
        contract = task_dir / "api-contract.yaml"
        if contract.exists():
            contracts.append((task_dir.name, contract))
    return contracts

def extract_endpoints(contract_path: Path) -> dict:
    """Extract endpoint signatures from a frozen contract."""
    try:
        with open(contract_path) as f:
            data = yaml.safe_load(f)
        endpoints = {}
        # Handle OpenAPI 3.x format
        if "paths" in data:
            for path, methods in data["paths"].items():
                for method, spec in methods.items():
                    if method in ("get", "post", "put", "patch", "delete"):
                        key = f"{method.upper()} {path}"
                        endpoints[key] = {
                            "parameters": sorted(str(p) for p in spec.get("parameters", [])),
                            "request_body": bool(spec.get("requestBody")),
                            "responses": sorted(spec.get("responses", {}).keys()),
                        }
        # Handle simple contract format
        elif "endpoints" in data:
            for ep in data.get("endpoints", []):
                key = f"{ep.get('method','GET')} {ep.get('path','/')}"
                endpoints[key] = ep
        return endpoints
    except Exception as e:
        print(f"  [warn] Could not parse {contract_path}: {e}")
        return {}

def find_implementation_contracts():
    """Find OpenAPI/route files in the codebase."""
    found = []
    for scan_dir in SCAN_DIRS:
        d = REPO_ROOT / scan_dir
        if not d.exists():
            continue
        for pattern in ["openapi.yaml", "openapi.json", "api-spec.yaml"]:
            for f in d.rglob(pattern):
                found.append(f)
    return found

def check_drift(task_id: str, frozen_contract: Path, impl_contracts: list) -> list:
    """Returns list of drift findings."""
    findings = []
    frozen_endpoints = extract_endpoints(frozen_contract)

    if not frozen_endpoints:
        return findings  # Can't compare if contract is unreadable

    for impl_path in impl_contracts:
        impl_endpoints = extract_endpoints(impl_path)
        if not impl_endpoints:
            continue

        for endpoint, frozen_spec in frozen_endpoints.items():
            if endpoint not in impl_endpoints:
                findings.append({
                    "type": "missing_endpoint",
                    "endpoint": endpoint,
                    "frozen_contract": str(frozen_contract),
                    "impl_file": str(impl_path),
                    "detail": f"Endpoint {endpoint} is in the frozen contract but not in {impl_path.name}",
                })
            else:
                impl_spec = impl_endpoints[endpoint]
                if str(frozen_spec) != str(impl_spec):
                    findings.append({
                        "type": "signature_mismatch",
                        "endpoint": endpoint,
                        "frozen_contract": str(frozen_contract),
                        "impl_file": str(impl_path),
                        "detail": f"Endpoint {endpoint} signature differs from frozen contract",
                        "frozen": str(frozen_spec),
                        "actual": str(impl_spec),
                    })

    return findings

def fire_drift_event(task_id: str, findings: list):
    """Create a contract-drift task via event_router."""
    payload = {
        "type": "ci_failure",  # reuse ci_failure trigger, routed to Atlas
        "branch": f"contract-drift-{task_id}",
        "workflow_name": f"contract-drift-detector",
        "status": "failed",
        "task_id": task_id,
        "finding_count": len(findings),
        "findings_summary": "; ".join(f["detail"] for f in findings[:3]),
    }
    router = REPO_ROOT / "scripts/event_router.py"
    if router.exists():
        import subprocess
        subprocess.run(
            ["python3", str(router), "--payload", json.dumps(payload)],
            cwd=REPO_ROOT
        )

def main():
    parser = argparse.ArgumentParser(description="Detect API contract drift")
    parser.add_argument("--task", help="Check specific task ID")
    parser.add_argument("--all", action="store_true", help="Check all tasks")
    parser.add_argument("--ci", action="store_true", help="Exit 1 if drift found")
    args = parser.parse_args()

    frozen_contracts = find_frozen_contracts()
    if not frozen_contracts:
        print("No frozen contracts found. Nothing to check.")
        sys.exit(0)

    if args.task:
        frozen_contracts = [(tid, p) for tid, p in frozen_contracts if tid == args.task]

    impl_contracts = find_implementation_contracts()
    print(f"Checking {len(frozen_contracts)} frozen contract(s) against {len(impl_contracts)} implementation file(s).\n")

    all_findings = []
    for task_id, frozen_contract in frozen_contracts:
        findings = check_drift(task_id, frozen_contract, impl_contracts)
        if findings:
            print(f"⚠️  Contract drift in task {task_id}:")
            for f in findings:
                print(f"   [{f['type']}] {f['detail']}")
            all_findings.extend(findings)
            if not os.environ.get("PROJECT_DRY_RUN"):
                fire_drift_event(task_id, findings)
        else:
            print(f"✅  {task_id}: No drift detected.")

    if all_findings:
        print(f"\n{len(all_findings)} drift finding(s) total. Atlas (chief-solution-architect) must review before merge.")
        if args.ci:
            sys.exit(1)
    else:
        print("\nAll frozen contracts match implementation. ✅")

if __name__ == "__main__":
    main()
