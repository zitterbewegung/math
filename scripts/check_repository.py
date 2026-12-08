#!/usr/bin/env python3
"""Check local Markdown targets, source hashes and common secret patterns."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import unquote, urlsplit

root = Path(__file__).resolve().parents[1]
files = [root / p for p in subprocess.check_output(
    ['git', 'ls-files', '--cached', '--others', '--exclude-standard'], cwd=root,
    text=True).splitlines()]
files = sorted(set(p for p in files if p.is_file()))
checked = 0
for p in files:
    if p.suffix != '.md':
        continue
    text = re.sub(r'```.*?```', '', p.read_text(), flags=re.S)
    for target in re.findall(r'\[[^\]\n]*\]\(([^)]+)\)', text):
        target = target.strip('<>')
        url = urlsplit(target)
        if url.scheme or url.netloc or not url.path:
            continue
        dest = (p.parent / unquote(url.path)).resolve()
        assert dest.is_relative_to(root), (p, target)
        assert dest.exists(), (p.relative_to(root), target)
        if url.fragment and dest.suffix == '.md':
            headings = re.findall(r'^#{1,6} (.+)$', dest.read_text(), flags=re.M)
            anchors = {re.sub(r'[^\w\- ]', '', h.lower()).replace(' ', '-') for h in headings}
            assert unquote(url.fragment) in anchors, (p, target)
        checked += 1
manifest = json.loads((root / 'metadata/source-manifest.json').read_text())
for entry in manifest['files']:
    p = root / entry['preserved_path']
    assert hashlib.sha256(p.read_bytes()).hexdigest() == entry['sha256'], p
# The two canonical primary sources also remain byte-identical to the input.
for entry in manifest['files']:
    if entry['archive_path'].startswith('sources/'):
        assert hashlib.sha256((root / entry['archive_path']).read_bytes()).hexdigest() == entry['sha256']
patterns = [r'gh[pousr]_[A-Za-z0-9]{30,}', r'github_pat_[A-Za-z0-9_]{30,}',
            r'AKIA[A-Z0-9]{16}', r'-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',
            r'(?:sk-' + r'proj-)[A-Za-z0-9_-]{30,}']
for p in files:
    text = p.read_bytes().decode('utf-8', errors='replace')
    for pattern in patterns:
        assert not re.search(pattern, text), ('Possible secret; inspect locally', p.relative_to(root))
print(f'Checked {checked} local Markdown links, {len(manifest["files"])} source hashes and {len(files)} files for common secret patterns.')
print('Secret-pattern checks do not certify the absence of all private information.')
