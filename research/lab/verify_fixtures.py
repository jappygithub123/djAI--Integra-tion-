#!/usr/bin/env python3
"""Check real IQ fixtures without executing external code or accessing devices."""
import hashlib
import json
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
m = json.loads((HERE / "fixtures.json").read_text())
registry = json.loads((ROOT / "sources.json").read_text())
source = next(s for s in registry["sources"] if s["id"] == "shramko-analog-fpv-link")
if source["commit"] != m["commit"]:
    raise SystemExit("Fixture source revision differs from lock")
base = ROOT.parent / source["path"] / m["source_path"]
for f in m["fixtures"]:
    p = base / f["file"]
    data = p.read_bytes()
    stride = 4 * f["lanes"]
    if len(data) != f["bytes"] or len(data) % stride:
        raise SystemExit(f"Size or stride mismatch: {p.name}")
    if hashlib.sha256(data).hexdigest() != f["sha256"]:
        raise SystemExit(f"Hash mismatch: {p.name}")
    lo, hi = 0, 0
    for (v,) in struct.iter_unpack("<h", data):
        lo, hi = min(lo, v), max(hi, v)
    if lo < -2048 or hi > 2048:
        raise SystemExit(f"Unexpected ADC range: {p.name}")
    samples = len(data) // stride
    print(f"{p.name}: {samples} samples/lane, {samples / f['rate_hz'] * 1000:.3f} ms, range {lo}..{hi}")
print("Verified all fixture hashes/layout/ranges; no decode or hardware claim.")
