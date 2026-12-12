"""Look up unmarked exterior-cover homology in the cumulative prime-knot census."""
import argparse
import json
from pathlib import Path
import sqlite3
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT))
from gaps.covers.cover_homology import normalize
from gaps.covers.raw_replay import RawSpectrum

DB = HERE.parent/'census/higher/checkpoint.sqlite'


class Table:
    def __init__(self, crossing_limit=15, database=DB):
        if crossing_limit not in (12,13,14,15):
            raise ValueError('crossing limit must be 12, 13, 14 or 15')
        self.limit = crossing_limit
        self.connection = sqlite3.connect(database.resolve().as_uri()+'?mode=ro', uri=True)
        columns = self.connection.execute('pragma table_info(knots)').fetchall()
        self.degrees = sorted(int(c[1][1:]) for c in columns if c[1].startswith('d') and c[1][1:].isdigit())

    def query(self, braid):
        braid = normalize([braid,braid])[0]
        engine = RawSpectrum(braid)
        return self.walk(engine.regina.spectrum)

    def walk(self, spectrum):
        conditions = ['crossings <= ?']
        terms = [self.limit]
        trace = []
        for d in self.degrees:
            where = ' and '.join(conditions)
            # A missing precomputation must never disqualify a genuine candidate.
            if self.connection.execute(f'select 1 from knots where {where} and d{d} is null limit 1',terms).fetchone():
                break
            value = spectrum(d)
            key = json.dumps(value,separators=(',',':'))
            sig = self.connection.execute('select id from sigs where degree=? and data=?',(d,key)).fetchone()
            conditions.append(f'd{d} = ?')
            terms.append(-1 if sig is None else sig[0])
            count = self.connection.execute('select count(*) from knots where '+' and '.join(conditions),terms).fetchone()[0]
            trace.append(dict(degree=d, count=count, spectrum=value))
            if count <= 1:
                break
        candidates = [n for n, in self.connection.execute('select name from knots where '+' and '.join(conditions)+' order by id',terms)]
        return dict(crossing_limit=self.limit, candidates=candidates, trace=trace,
                    status='unique_in_table' if len(candidates)==1 else ('no_table_match' if not candidates else 'ambiguous_in_table'))


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('braid',type=Path)
    p.add_argument('--through',type=int,choices=[12,13,14,15],default=15)
    args=p.parse_args()
    print(json.dumps(Table(args.through).query(json.loads(args.braid.read_text()))))
