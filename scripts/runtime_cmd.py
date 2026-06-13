#!/usr/bin/env python3
"""
runtime_cmd.py — Assemble the launch argv for an agent on the active runtime.

Given a task, an agent slug, and the opening prompt (read from a file), it
resolves the runtime, selects the model (cheapest capable — select_model.py),
and fills the runtime's command template from runtimes.yaml. Emits JSON:

  {"runtime","provider","model","write","isolate_worktree","manual","argv":[...]}

launch_agent.sh consumes this and execs argv (or, for the manual runtime, prints
the prompt). Keeping the command logic here (data-driven from runtimes.yaml) means
new runtimes are added by editing config, not scripts.

Usage:
  python3 scripts/runtime_cmd.py --task TASK-1001 --agent backend-lead \
      --prompt-file /tmp/p.txt [--runtime auto]
"""
import argparse
import json
import shlex
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import select_model as sm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]


def is_write_capable(slug: str) -> bool:
    f = ROOT / ".cursor" / "agents" / f"{slug}.md"
    if not f.exists():
        return False
    for line in f.read_text().splitlines():
        if line.strip().lower().startswith("readonly:"):
            return line.split(":", 1)[1].strip().lower() == "false"
    return False


def build_argv(rt: dict, model: str | None, write: bool, prompt: str) -> list:
    tmpl = rt.get("template", "") or ""
    if not tmpl:
        return []
    model_part = ""
    if model:
        model_part = (rt.get("model_flag", "") or "").replace("{MODEL}", model)
    write_part = (rt.get("write_flags", "") if write else rt.get("read_flags", "")) or ""
    s = (tmpl
         .replace("{BIN}", rt.get("bin", ""))
         .replace("{MODEL}", model_part)
         .replace("{WRITE}", write_part))
    head, _, tail = s.partition("{PROMPT}")
    argv = shlex.split(head)
    if "{PROMPT}" in tmpl:
        argv += [prompt]
        argv += shlex.split(tail)
    return argv


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--task", required=True)
    ap.add_argument("--agent", required=True)
    ap.add_argument("--prompt-file", required=True)
    ap.add_argument("--runtime", default=None)
    args = ap.parse_args()

    c = sm.cfgs()
    runtime = sm.resolve_runtime(args.runtime, c)
    rt = (c["runtimes"]["runtimes"].get(runtime) or {})
    info = sm.select(args.agent, runtime, c)
    write = is_write_capable(args.agent)
    prompt = Path(args.prompt_file).read_text()

    manual = (rt.get("provider") == "none") or not rt.get("template")
    out = {
        "runtime": runtime,
        "provider": rt.get("provider", "none"),
        "model": info.get("model"),
        "model_source": info.get("source"),
        "write": write,
        "isolate_worktree": bool(rt.get("isolate_worktree", False)) and write,
        "manual": manual,
        "argv": [] if manual else build_argv(rt, info.get("model"), write, prompt),
    }
    print(json.dumps(out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
