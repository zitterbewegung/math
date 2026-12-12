"""Find and replay a strand-rerouting certificate using the Python standard library."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "diagram"))
from bridge_check import verify
from bridge_search import search
from lift import validate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pair", type=Path, help="JSON array of two [strand count, word] entries")
    parser.add_argument("--verify", type=Path, help="replay a saved JSON certificate")
    parser.add_argument("--layers", type=int, default=6)
    parser.add_argument("--width", type=int, default=16, help="maximum diagrams kept per side per layer")
    args = parser.parse_args()
    if args.layers < 0 or args.width < 1:
        parser.error("layers must be nonnegative and width must be positive")
    pair=json.loads(args.pair.read_text())
    validate(pair)
    if args.verify:
        cert=json.loads(args.verify.read_text())
        if cert.get("method")!="diagram-bridge" or cert.get("verdict")!="equivalent" or json.dumps(cert.get("pair"))!=json.dumps(pair):
            raise ValueError("certificate header or input mismatch")
        verify(pair,cert["witness"])
        print(json.dumps({"verdict":"equivalent","verified":True}))
        return 0
    witness=search(pair,layers=args.layers,width=args.width)
    if witness is None:
        print(json.dumps({"status":"unknown"}))
        return 1
    verify(pair,witness)
    print(json.dumps({"method":"diagram-bridge","verdict":"equivalent","pair":pair,"witness":witness}))
    return 0


if __name__=="__main__":
    raise SystemExit(main())
