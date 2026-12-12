"""Build the update without modifying either historical source archive."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json

root=Path(__file__).resolve().parent
module=root/"module"
vendor=root/"vendor"
originals={
    "iqp_geometry_research.zip":"f038fcdd0bc4f2986bc8d91ec9d6004fc6486277f3d53cc13f109248d32b9ea6",
    "iqp_hidden_coordinate_benchmark.zip":"14cf82c588f74735468bea2b2e53d3674b9bd55c59e7243ea529f8a7f769018e",
}
for file,digest in originals.items():
    assert sha256((vendor/file).read_bytes()).hexdigest()==digest
assert len(list((module/"cases").glob("*.json")))==10
s=json.loads((module/"results"/"warm_support.json").read_text())
assert sum(r["draws_checked"] for r in s)==16000 and not any(r["off_support"] for r in s)
files=[root/"REPORT.md",Path(__file__),*(vendor/n for n in originals)]
files.extend(f for f in module.rglob("*") if f.is_file() and f.suffix in {".py",".txt",".md",".csv",".json",".jsonl"})
dest=root.parent/"iqp_benchmark_matrix_modules.zip"
with ZipFile(dest,"w",ZIP_DEFLATED) as z:
    for f in files:
        z.write(f,str(f.relative_to(root)))
    z.writestr("SHA256SUMS.txt","".join(f"{sha256(f.read_bytes()).hexdigest()}  {f.relative_to(root)}\n" for f in files))
with ZipFile(dest) as z:
    assert z.testzip() is None and len(z.namelist())==len(files)+1
    for line in z.read("SHA256SUMS.txt").decode().splitlines():
        digest,name=line.split("  ",1)
        assert sha256(z.read(name)).hexdigest()==digest
print(dest,dest.stat().st_size)
