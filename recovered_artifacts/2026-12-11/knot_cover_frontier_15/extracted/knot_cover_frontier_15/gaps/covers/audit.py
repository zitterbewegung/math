"""Check archived cover certificates and reproduce the degree-six exploration."""

from copy import deepcopy
from pathlib import Path
import json

import cover_homology as ch
import raw_replay as raw

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent


def rows(path):
    return {r["id"]: r for r in json.loads(path.read_text())}


def main():
    panels = ((ROOT / "forward/data/combined.json", HERE / "development.json"),
              (ROOT / "gaps/holdout/cases.json", HERE / "holdout.json"))
    total = 0
    for data_path, results_path in panels:
        cases = rows(data_path)
        for run in json.loads(results_path.read_text())["runs"]:
            pair, cert = cases[run["id"]]["pair"], run["certificate"]
            if cert is None:
                assert raw.discover(pair) is None
                continue
            assert raw.replay(pair, cert)
            total += 1
    print(f"{total} archived mismatch certificates accepted by raw reconstruction")

    cases = rows(panels[0][0])
    report = json.loads(panels[0][1].read_text())["runs"][0]
    pair, cert = cases[report["id"]]["pair"], report["certificate"]
    for mutation in ("factor", "multiplicity", "input", "degree"):
        tampered = deepcopy(cert)
        last = tampered["spectra"][-1]
        if mutation == "factor":
            last["left"][0][0].append(1234567)
        elif mutation == "multiplicity":
            last["right"][0][1] += 1
        elif mutation == "input":
            tampered["pair_sha256"] = "0" * 64
        else:
            last["degree"] = True
        assert not raw.replay(pair, tampered) and not ch.replay(pair, tampered)
    assert not raw.replay(list(reversed(pair)), cert)
    assert raw.discover([[1, []], [3, [1, -2]]]) is None
    print("Input substitution and altered degree, factor, multiplicity and digest rejected")

    for record in json.loads((HERE / "counts.json").read_text()):
        pair = cases[record["id"]]["pair"]
        for d, counts in record["connected_cover_counts"].items():
            result = []
            for endpoint in pair:
                num, eq = raw.wirtinger(endpoint)
                plan = raw.seed_plan(num, eq)
                result.append(sum(1 for _ in raw.representations(num, plan, int(d))))
            assert counts == result
    print("All 48 degree-specific development count comparisons independently reproduced")

    cases = rows(panels[1][0])
    experiment = json.loads((HERE / "holdout_six_exploration.json").read_text())
    pair = cases[experiment["id"]]["pair"]
    d = experiment["degree"]
    assert experiment["post_holdout"] and d == 6
    a = [ch._spectrum(ch._exterior(e), d, "low_index") for e in pair]
    b = [raw.RawSpectrum(e).spectrum(d) for e in pair]
    assert a == b == experiment["complete_spectra"] and a[0] != a[1]
    print("Post-holdout degree-six mismatch independently reproduced")


if __name__ == "__main__":
    main()
