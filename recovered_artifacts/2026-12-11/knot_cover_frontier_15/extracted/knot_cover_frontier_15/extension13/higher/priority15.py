"""Freeze higher-multiplicity buckets plus eight random two-member buckets."""
import json
from pathlib import Path
from random import Random
HERE=Path(__file__).resolve().parent
PANEL=HERE.parent/"census/higher"
old={name for bucket in json.loads((PANEL/"ties_d6_through14.json").read_text()) for name in bucket}
buckets=json.loads((PANEL/"ties_d6_through15.json").read_text())
large=[b for b in buckets if len(b)>2]
eligible=sorted((sorted(b) for b in buckets if len(b)==2 and old.isdisjoint(b)))
sample=Random(15070028).sample(eligible,8)
chosen=large+sample
payload=json.dumps(chosen,indent=2)+"\n"
out=HERE/"priority15.json"
if out.exists() and out.read_text()!=payload:
    raise ValueError("Frozen cohort changed")
out.write_text(payload)
print(len(chosen),"buckets",sum(map(len,chosen)),"endpoints")
