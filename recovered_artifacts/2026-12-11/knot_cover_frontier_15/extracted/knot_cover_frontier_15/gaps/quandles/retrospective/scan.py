"""Search the larger quandle catalog after inspection of fresh four-table ties."""
import argparse
import json
from pathlib import Path
import sys
from time import perf_counter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build_catalog import candidates
from colorings import ROOT, count_colors, validate


def get_misses():
    cases = {}
    for region, output in [('', 'holdout'), ('remaining','remaining')]:
        rows = json.loads((ROOT/'gaps/holdout'/region/'cases.json').read_text())
        reports = {r['id']:r for r in map(json.loads,(HERE.parent/f'{output}.jsonl').read_text().splitlines())}
        for row in rows:
            if row['expected'] == 'inequivalent' and reports[row['id']]['verdict'] == 'unknown':
                cases[row['id']] = row['pair']
    if len(cases) != 19:
        raise ValueError('expected 19 frozen misses')
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('rig', type=Path)
    parser.add_argument('classes', type=Path)
    parser.add_argument('outdir', type=Path)
    args = parser.parse_args()
    args.outdir.mkdir(exist_ok=True, parents=True)
    cases = get_misses()
    hits, used = {}, {}
    started = perf_counter()
    tested = counts_run = 0
    for name, matrix in candidates(args.rig, args.classes):
        try:
            table = validate(matrix)
        except ValueError as exc:
            if str(exc) == 'pinning requires a transitive action':
                continue
            raise
        tested += 1
        for ident, pair in cases.items():
            if ident in hits:
                continue
            t = perf_counter()
            counts = [count_colors(b,table) for b in pair]
            counts_run += 2
            if counts[0] != counts[1]:
                hits[ident]={'table':name,'counts':counts,'count_seconds':perf_counter()-t,'tables_through_hit':tested}
                used[name] = matrix.tolist()
                print(ident,name,counts,round(perf_counter()-started,4),flush=True)
        if len(hits)==len(cases):
            break
    data = {'post_hoc':True,'tables_examined':tested,'endpoint_counts':counts_run,'wall_seconds':perf_counter()-started,
            'missing':sorted(set(cases)-hits.keys()),'hits':hits}
    print('Missing',data['missing'],'seconds',data['wall_seconds'],flush=True)
    (args.outdir/'results.json').write_text(json.dumps(data, indent=2)+'\n')
    (args.outdir/'tables.json').write_text(json.dumps(used,separators=(',',':'))+'\n')


if __name__ == '__main__':
    main()
