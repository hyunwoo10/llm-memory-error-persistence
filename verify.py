"""Verify the recorded study offline without generating new responses."""
import csv
import json
from pathlib import Path
from shutil import copytree
import subprocess
import sys
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
data = root / "results"

def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.reader(stream))

with TemporaryDirectory() as tmp:
    work = copytree(root / "experiment", Path(tmp) / "study")
    records = json.loads((data / "records.json").read_text(encoding="utf8"))
    raw = work / "results"
    raw.mkdir()
    for name, obj in records.items():
        if Path(name).name != name or not name.endswith((".json", ".request")):
            raise ValueError(name)
        (raw / name).write_text(json.dumps(obj, ensure_ascii=False), encoding="utf8")
    for script in ("audit.py", "contrasts.py"):
        subprocess.run([sys.executable, "-X", "utf8", script], cwd=work, check=True)
    for name in ("responses.csv", "summary.csv", "pairs.csv", "contrasts.csv"):
        if rows(work / name) != rows(data / name):
            raise ValueError("Mismatch in " + name)
        print("Verified", name)
