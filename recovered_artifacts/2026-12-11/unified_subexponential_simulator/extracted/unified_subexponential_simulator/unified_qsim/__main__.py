"""JSON circuit command-line interface. Run python3 -m unified_qsim --help."""
import argparse
import json
from pathlib import Path

from . import SimulatorConfig, UnifiedSimulator


def main():
    parser = argparse.ArgumentParser(description="Exact unified quantum simulator")
    parser.add_argument("circuit", type=Path, help="JSON with n, gates, optional input_state")
    parser.add_argument("--query", choices=["amplitude", "probability", "event", "sample"],
                        default="probability")
    parser.add_argument("--outcome", type=int, default=0)
    parser.add_argument("--event", default="{}", help='JSON wire-to-bit mapping, e.g. \'{"0":1}\'')
    parser.add_argument("--shots", type=int, default=100)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--no-algebra", action="store_true")
    parser.add_argument("--max-nodes", type=int, default=200000)
    parser.add_argument("--max-seconds", type=float, default=30)
    args = parser.parse_args()
    payload = json.loads(args.circuit.read_text())
    config = SimulatorConfig(enable_algebra=not args.no_algebra,
                             max_nodes=args.max_nodes, max_seconds=args.max_seconds)
    simulator = UnifiedSimulator(payload["n"], payload["gates"],
                                 input_state=payload.get("input_state", 0), config=config)
    if args.query == "amplitude":
        result = simulator.amplitude(args.outcome).to_dict()
    elif args.query == "probability":
        result = simulator.probability(args.outcome).to_dict()
    elif args.query == "event":
        event = {int(k): v for k, v in json.loads(args.event).items()}
        result = simulator.event_probability(event).to_dict()
    else:
        result = simulator.sample(args.shots, seed=args.seed)
    print(json.dumps({"query": args.query, "result": result, "stats": simulator.stats()}, indent=2))


if __name__ == "__main__":
    main()
