"""Post-holdout degree-six ablation on all twelve-crossing ties missed at d <= 5."""

from pathlib import Path
from time import perf_counter
import json
import raw_replay as raw

HERE = Path(__file__).resolve().parent


def main():
    rows = []
    for name, data in (("holdout", "../holdout/cases.json"),
                       ("remaining", "../holdout/remaining/cases.json")):
        cases = {r["id"]: r for r in json.loads((HERE / data).read_text())}
        runs = json.loads((HERE / f"{name}.json").read_text())["runs"]
        for result in runs:
            case = cases[result["id"]]
            if result["certificate"] or case["expected"] != "inequivalent":
                continue
            t = perf_counter()
            cert = raw.discover(case["pair"], degrees=(6,), backend="regina")
            t1 = perf_counter()
            check = raw.discover(case["pair"], degrees=(6,), backend="permutations")
            t2 = perf_counter()
            rows.append({"id":case["id"], "certificate":cert, "independent_agreement":cert==check,
                         "regina_s":t1-t, "raw_permutations_s":t2-t1})
            print(case["id"],bool(cert),cert==check,round(t1-t,3),round(t2-t1,3),flush=True)
    (HERE / "census_six.json").write_text(json.dumps({"post_holdout":True,"runs":rows},indent=2)+"\n")
    if not all(row["independent_agreement"] for row in rows):
        raise SystemExit("Independent comparison failed")


if __name__ == "__main__":
    main()
