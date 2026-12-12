import solver
from frontier import bracket
def merged(pair,method):
    for b in pair:solver.validate(b)
    values=[bracket(b)[0] for b in pair]
    if values[0]==values[1]:raise ValueError("equal values: inconclusive")
    return dict(pair=pair,method=method,values=values,verdict="inequivalent")

if __name__=="__main__":
    import argparse,json
    from pathlib import Path
    parser=argparse.ArgumentParser()
    parser.add_argument("pair")
    parser.add_argument("--verify")
    parser.add_argument("--limit",type=int,default=1000)
    args=parser.parse_args()
    pair=json.loads(Path(args.pair).read_text())
    solver.bracket=merged
    if args.verify:
        print(solver.replay(pair,json.loads(Path(args.verify).read_text())))
    else:
        cert=solver.solve(pair,args.limit)
        if cert:solver.replay(pair,cert)
        print(json.dumps(cert or {"status":"inconclusive"},indent=2))
