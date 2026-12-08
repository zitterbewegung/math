#!/usr/bin/env python3
"""Check catalogue consistency; this does not prove mathematics."""
import json
import re
from collections import Counter
from pathlib import Path

root = Path(__file__).resolve().parents[1]
claims = json.loads((root / 'metadata/claims.json').read_text())
families = json.loads((root / 'metadata/families.json').read_text())
statuses = {'PROVED', 'FORMALLY_VERIFIED', 'REPORTED_UNVERIFIED', 'CONDITIONAL',
            'COMPUTATIONAL_EVIDENCE', 'CONJECTURE', 'DISPROVED', 'OPEN_GAP'}
ids = {c['id'] for c in claims}
fids = {f['id'] for f in families}
assert len(ids) == len(claims), 'Duplicate claim IDs'
assert len(fids) == len(families), 'Duplicate family IDs'
for f in families:
    assert (root / f['ledger']).is_file(), f
    assert f['claim_count'] == sum(c['family'] == f['id'] for c in claims), f
for c in claims:
    cid = c['id']
    assert c['family'] in fids and c['status'] in statuses, cid
    for key in ('file', 'statement_ref', 'definitions_ref', 'limitations_ref',
                'references_ref', 'revision_history_ref'):
        assert (root / c[key]).is_file(), (cid, key)
    for path in c['source_refs']:
        assert (root / path).is_file(), (cid, path)
    ledger = (root / c['file']).read_text()
    # Status must occur alongside the ID in the actual family ledger.
    assert re.search(re.escape(cid) + r'[^\n]*\b' + c['status'] + r'\b', ledger), cid
    assert c['dependencies'] is None or all(d in ids and d != cid for d in c['dependencies']), cid
    if c['status'] in {'PROVED', 'DISPROVED'}:
        manuscript = (root / c['proof']).read_text()
        assert re.search(r'^## Theorem ' + re.escape(cid) + r':', manuscript, re.M), cid
        section = manuscript.split('## Theorem ' + cid + ':', 1)[1].split('\n## ', 1)[0]
        assert '**Proof.**' in section, cid
    # No formal proof was supplied; never permit a label without extending this check.
    assert c['status'] != 'FORMALLY_VERIFIED', 'Formal proof replay configuration required'
by_id = {c['id']: c for c in claims}
def visit(cid, active, done):
    assert cid not in active, ('Dependency cycle', cid)
    if cid in done:
        return
    for dep in by_id[cid]['dependencies'] or []:
        visit(dep, active | {cid}, done)
    done.add(cid)
done = set()
for cid in ids:
    visit(cid, set(), done)
print(f'Validated {len(claims)} claims, {len(families)} families, paths, labels and dependency graph.')
print(dict(sorted(Counter(c['status'] for c in claims).items())))
