from collections import Counter
from pathlib import Path


KINDS = ["<空行>", "data:", "<注释>", "<无冒号>"]
BASE_DIR = Path(__file__).resolve().parent 

def kind(line):
    if line == "":
        return "<空行>"
    if line.startswith(":"):
        return "<注释>"
    if ":" in line:
        return line.split(":", 1)[0] + ":"
    return "<无冒号>"

for name in ["stream_raw", "stream_usage", "stream_nothink"]:
    lines = (BASE_DIR / "cases" / f"{name}.txt").read_text().splitlines()
    c = Counter(kind(l) for l in lines)
    print(f"{name}  总行数 {len(lines)}")
    for k in KINDS:
        print(f"  {k:8} {c.get(k, 0)}")