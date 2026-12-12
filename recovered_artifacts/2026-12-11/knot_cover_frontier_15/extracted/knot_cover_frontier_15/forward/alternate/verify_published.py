"""Check signed alignment of the twelve published pairs at fixed bracket A=2."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'engine'))
from bracket_certify import skein, validate
from frontier import bracket


def writhe(word):
    return sum(1 if g > 0 else -1 for g in word)


def evaluate(word):
    braid = [4, word]
    validate(braid)
    value, _ = bracket(braid)
    if value != skein(braid):
        raise ValueError('state-sum and frontier bracket disagree')
    return value


def aligned_rows():
    source = json.loads((HERE / 'published_four_braids.json').read_text())
    for row in source:
        a, b = row['katlas'], row['shinjo_stoimenow']
        negated = [-x for x in b]
        baseline, raw, mirrored = map(evaluate, (a, b, negated))
        matches = [s for s,v in [(1,raw),(-1,mirrored)] if v == baseline]
        if len(matches) != 1:
            raise ValueError(f"ambiguous mirror alignment for {row['knot']}")
        sign, = matches
        if writhe(a) != sign*writhe(b):
            raise ValueError('minimal-strand writhe check failed')
        yield dict(knot=row['knot'], sign=sign, bracket_atlas=baseline,
                   bracket_printed=raw, bracket_mirrored=mirrored,
                   pair=[[4,a],[4,[sign*g for g in b]]])


if __name__ == '__main__':
    print(json.dumps(list(aligned_rows()), indent=2))
