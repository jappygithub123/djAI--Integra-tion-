#!/usr/bin/env python3
"""Replay each independent fixture, compare decoder counters across chunk sizes."""
import argparse
import hashlib
import json
import tempfile
from compare import verified_pair
from quality import require_inventory
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--decoder",type=Path,required=True)
    p.add_argument("--output",type=Path,required=True)
    args=p.parse_args()
    m=json.loads((HERE/"fixtures.json").read_text())
    base=ROOT/"research/upstream/shramko-analog-fpv-link"/m["source_path"]
    require_inventory(m["fixtures"])
    results=[]
    for f in m["fixtures"]:
        path=base/f["file"]
        raw=path.read_bytes()
        if len(raw)!=f["bytes"] or hashlib.sha256(raw).hexdigest()!=f["sha256"]:
            raise ValueError(f"Fixture changed: {path}")
        for lane in range(f["lanes"]):
            with tempfile.TemporaryDirectory() as directory:
                runs, _, verdict = verified_pair(args.decoder.resolve(), path, f, lane, Path(directory))
            results.append(dict(file=f["file"], lane=lane, rate_hz=f["rate_hz"], partial_capture=True,
                                chunk_metrics_match=True, chunk_image_equal=True, quality=verdict,
                                runs=[dict(chunk=c, **r) for c,r in zip((1024,8192),runs)]))
    report=dict(schema=2,source=m["source"],source_commit=m["commit"],license=m["license"],attribution=m["attribution"],results=results,limitations="Partial captures; contrast and sync checks only, no complete-field claim. CPU time host-specific. Decoder provenance unresolved; research only.")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n")
    for r in results:
        print(r["file"],r["lane"],"chunk_equal",r["chunk_metrics_match"],r["runs"])
if __name__=="__main__":
    main()
