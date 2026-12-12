# Narrow beam for positive certificates

`deep_pickup.py` first calls the original strand-pickup search with 12 layers and width 4. Every reconnection follows a shortest dual path and every replacement preserves or decreases the crossing count. The second pass uses the original defaults of 6 layers, width 16, one edge of path slack, and up to one additional crossing. A positive certificate has the original `diagram-bridge` schema. The checker reconstructs the closure from each input and verifies each pair of bridge cuts on spherical diagrams.

The earlier 9_5 miss motivated this setting. This is a retrospective run on the original 55 and previous 20 validation pairs. The narrow pass found 13 of 22 positives in the original panel and 7 of 10 in previous validation. The second pass certified the remaining 9 and 3, respectively. A fresh process replayed all 32 positive certificates. The 11-move 9_5 proof took 0.1403 seconds to find and verify, with a separate replay of 0.0036 seconds. The 43 negative pairs all exhausted the search.

Both benchmark passes receive only the ordered pair as discovery input. The harness starts a fresh process per pair, with a one-second discovery deadline that includes verification and a separate one-second deadline for independent replay. Child processes inherit already imported code but never inherit case-specific search caches.

```sh
python gaps/bridge/benchmark.py forward/data/combined.json /tmp/bridge_panel.jsonl
python gaps/bridge/benchmark.py recovery/validation/cases.json /tmp/bridge_validation.jsonl
```
