#!/usr/bin/env python3
from pathlib import Path
import re, sys

root = Path(__file__).resolve().parents[1]
errors = []
warnings = []

def frontmatter(path):
    text = path.read_text(encoding='utf-8')
    if not text.startswith('---\n'):
        errors.append(f'{path}: missing YAML frontmatter')
        return {}, text
    parts = text.split('---\n', 2)
    if len(parts) < 3:
        errors.append(f'{path}: malformed frontmatter')
        return {}, text
    meta = {}
    for line in parts[1].splitlines():
        if ':' in line and not line.startswith(' '):
            k, v = line.split(':', 1)
            meta[k.strip()] = v.strip()
    return meta, parts[2]

agents = list((root / '.cursor' / 'agents').glob('*.md'))
if not agents: errors.append('No agents found')
for path in agents:
    meta, body = frontmatter(path)
    for key in ['name', 'description', 'model']:
        if not meta.get(key): errors.append(f'{path}: missing {key}')
    if meta.get('name') != path.stem:
        errors.append(f'{path}: name must equal filename stem')
    if meta.get('model') != 'inherit':
        warnings.append(f'{path}: portable package expects model: inherit')
    if 'Preferred model profile' not in body:
        errors.append(f'{path}: missing preferred model profile')

rules = list((root / '.cursor' / 'rules').glob('*.mdc'))
if not rules: errors.append('No rules found')
for path in rules:
    meta, _ = frontmatter(path)
    if 'alwaysApply' not in meta: errors.append(f'{path}: missing alwaysApply')
    if 'description' not in meta: errors.append(f'{path}: missing description')

skills = list((root / '.cursor' / 'skills').glob('*/SKILL.md'))
if not skills: errors.append('No skills found')
for path in skills:
    meta, _ = frontmatter(path)
    if meta.get('name') != path.parent.name:
        errors.append(f'{path}: skill name must match directory')
    if not meta.get('description'):
        errors.append(f'{path}: missing description')

routing = (root / '.project' / 'config' / 'model-routing.yaml').read_text()
for path in agents:
    name = path.stem
    if re.search(rf'^  {re.escape(name)}:', routing, flags=re.M) is None:
        errors.append(f'model-routing.yaml: missing role {name}')

print(f'Agents: {len(agents)}')
print(f'Rules:  {len(rules)}')
print(f'Skills: {len(skills)}')
for w in warnings: print('WARNING:', w)
for e in errors: print('ERROR:', e)
if errors:
    sys.exit(1)
print("Aria's Agent Fleet validation passed.")
