#!/usr/bin/env python3
from pathlib import Path
import argparse

parser = argparse.ArgumentParser()
parser.add_argument('task_id')
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
task = root / '.project' / 'tasks' / args.task_id
if not task.exists(): raise SystemExit('Task not found')
print((task / 'STATUS.md').read_text() if (task / 'STATUS.md').exists() else 'No STATUS.md')
print('\nArtifacts:')
for p in sorted(task.rglob('*')):
    if p.is_file(): print('-', p.relative_to(task))
