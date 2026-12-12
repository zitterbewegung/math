"""Package the update alongside unmodified original research archives."""
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent
retained = ("iqp_benchmark_matrix_modules.zip", "nohint_quantum_benchmark.zip",
            "unified_quantum_simulator.zip", "quantum_gadget_research.zip",
            "quandle_sector_compression.zip", "signature_priorities_research.zip")
files = [root / file for file in ("REPORT.md", "RESULTS.md", "requirements.txt", "render.py", "package.py")]
files.extend(root / "retained" / file for file in retained)
for folder in ("families", "engine"):
    files.extend(sorted(f for f in (root / folder).iterdir()
                        if f.is_file() and f.suffix in (".py", ".md", ".json", ".log")))
assert sha256((root / "retained" / retained[0]).read_bytes()).hexdigest() ==     sha256((root.parent / retained[0]).read_bytes()).hexdigest()
dest = root.parent / "quantum_simulator_benchmark_non_iqp_update.zip"
with ZipFile(dest, "w", ZIP_DEFLATED) as z:
    for file in files:
        z.write(file, str(file.relative_to(root)))
    z.writestr("SHA256SUMS.txt", "".join(
        f"{sha256(f.read_bytes()).hexdigest()}  {f.relative_to(root)}\n" for f in files))
with ZipFile(dest) as z:
    assert z.testzip() is None and len(z.namelist()) == len(files) + 1
    for line in z.read("SHA256SUMS.txt").decode().splitlines():
        expected, name = line.split("  ", 1)
        assert sha256(z.read(name)).hexdigest() == expected
print(dest, dest.stat().st_size, len(files), "verified files")
