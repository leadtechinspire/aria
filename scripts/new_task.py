#!/usr/bin/env python3
from pathlib import Path
import argparse, shutil, re

parser = argparse.ArgumentParser(description='Create a task workspace.')
parser.add_argument('task_id')
parser.add_argument('title')
args = parser.parse_args()

if not re.fullmatch(r'[A-Z][A-Z0-9]+-\d+', args.task_id):
    raise SystemExit('Task ID must look like TASK-1234')

root = Path(__file__).resolve().parents[1]
task = root / '.project' / 'tasks' / args.task_id
if task.exists():
    raise SystemExit(f'{task} already exists')

task.mkdir(parents=True)
for folder in ['evidence/screenshots', 'evidence/logs', 'handoffs', 'reviews']:
    (task / folder).mkdir(parents=True, exist_ok=True)

template = (root / '.project' / 'templates' / 'task-packet.yaml').read_text()
template = template.replace('TASK-0000', args.task_id).replace('Replace with title', args.title)
(task / 'task-packet.yaml').write_text(template)
(task / 'STATUS.md').write_text(f'# {args.task_id}: {args.title}\n\nStatus: new\n\n## Current owner\nHuman owner\n\n## Next action\nRun triage.\n')
print(task)
