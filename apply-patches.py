#!/usr/bin/env python3
"""Check pinned bases and replay the TB371FC 0073 patch set."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source_tree', type=Path)
    args = parser.parse_args()
    root = args.source_tree.resolve(strict=True)
    package = Path(__file__).resolve().parent
    plan = json.loads((package / 'source-lock.json').read_text(encoding='utf-8'))
    pending = []
    for item in plan['modified_projects']:
        project = root / item['project']
        command = ['git', '-C', str(project)]
        head = subprocess.check_output(command + ['rev-parse', 'HEAD'], text=True).strip()
        if head != item['upstream_revision']:
            raise SystemExit(f'{item["project"]}: unexpected upstream commit {head}')
        patch = package / item['patch']
        if hashlib.sha256(patch.read_bytes()).hexdigest() != item['sha256']:
            raise SystemExit(f'{patch.name}: patch checksum mismatch')
        if subprocess.run(command + ['apply', '--reverse', '--check', str(patch)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0:
            continue
        subprocess.run(command + ['apply', '--check', str(patch)], check=True)
        pending.append((command, patch))
    for command, patch in pending:
        subprocess.run(command + ['apply', str(patch)], check=True)
    print(f'{len(pending)} patches applied, {len(plan["modified_projects"]) - len(pending)} already present')


if __name__ == '__main__':
    main()
