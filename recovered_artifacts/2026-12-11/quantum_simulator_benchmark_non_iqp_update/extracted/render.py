"""Produce a compact benchmark table from the fresh records."""
import json
from pathlib import Path

root = Path(__file__).resolve().parent
family = json.loads((root / "families" / "results.json").read_text())
dynamic = json.loads((root / "engine" / "nullity_results.json").read_text())
shor = json.loads((root / "families" / "order_sampling.json").read_text())
assert len(family["rows"]) == 16 and max(r["absolute_error"] for r in family["rows"]) < 2.6e-15
assert len(dynamic) == 5 and sum(r["checked_draws"] for r in dynamic) == 15000
assert all(r["exact_probability"] == "975/8192" for r in dynamic)
assert shor["discovered_order"] == 6 and shor["total_draws"] == 1000

lines = ["# Fresh non-IQP benchmark results", "",
         "Family rows measure one selected output, with median wall-clock time over three runs. See the main report for access assumptions and accuracy.", "",
         "| Circuit family | Wires | Output | Specialized CPU ms | Dense reference CPU ms | Absolute error |",
         "|---|---:|---|---:|---:|---:|"]
for r in family["rows"]:
    lines.append(f'| {r["family"]} | {r["logical_wires"]} | {r["query"]} | '
                 f'{1e3*r["specialized_s"]:.5g} | {1e3*r["dense_reference_s"]:.5g} | {r["absolute_error"]:.3g} |')
lines += ["", "## Interleaved Clifford+CCZ with an independent GHZ register", "",
          "| Wires | Gates | Backend | Cold probability ms | 1,000 warm draws s |",
          "|---:|---:|---|---:|---:|"]
for r in dynamic:
    lines.append(f'| {r["n"]} | {r["gates"]} | {r["backend"]} | '
                 f'{1e3*r["cold_s"]:.5g} | {r["warm_1000_s"]:.5g} |')
lines.extend(["", "The exact joint probability is 975/8192. All 15,000 tested draws were on the exact support. qsim was run only at 18 wires. The static certificate declined both circuits.",
              "", "## Exact ideal order-finding draw", "",
              f'The public instance used modulus {shor["modulus"]}, base {shor["base"]}, and {shor["counting_qubits"]} counting bits. '
              f'The classical search found order {shor["discovered_order"]}. Preparation plus the first exact draw took '
              f'{1e3*shor["cold_order_plus_first_sample_s"]:.3g} ms. '
              f'1,000 additional exact counting-register draws took {1e3*shor["warm_1000_exact_draws_s"]:.3g} ms.', ""])
(root / "RESULTS.md").write_text("\n".join(lines))
