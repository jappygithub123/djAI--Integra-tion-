#!/usr/bin/env python3
"""Replay each independent fixture, compare decoder counters across chunk sizes."""
import argparse
import hashlib
import json
import subprocess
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
    results=[]
    for f in m["fixtures"]:
        path=base/f["file"]
        raw=path.read_bytes()
        if len(raw)!=f["bytes"] or hashlib.sha256(raw).hexdigest()!=f["sha256"]:
            raise ValueError(f"Fixture changed: {path}")
        for lane in range(f["lanes"]):
            runs=[]
            for chunk in (1024,8192):
                out=subprocess.check_output([str(args.decoder.resolve()),str(path),str(f["rate_hz"]),str(f["lanes"]),str(lane),str(chunk)],text=True)
                row=json.loads(out)
                if row["samples"]!=f["bytes"]//(4*f["lanes"]):
                    raise ValueError("Sample count mismatch")
                runs.append(dict(chunk=chunk,**row))
            metrics=("samples","fields","hsync","vsync","color_locked","color_lines")
            same=all(runs[0][k]==runs[1][k] for k in metrics)
            results.append(dict(file=f["file"],lane=lane,rate_hz=f["rate_hz"],partial_capture=True,chunk_metrics_match=same,runs=runs))
    report=dict(schema=1,source=m["source"],source_commit=m["commit"],license=m["license"],attribution=m["attribution"],results=results,limitations="Partial captures; no image quality or complete-field claim. CPU time host-specific. Decoder provenance unresolved; research only.")
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(report,indent=2)+"\n")
    for r in results:
        print(r["file"],r["lane"],"chunk_equal",r["chunk_metrics_match"],r["runs"])
    if not all(r["chunk_metrics_match"] for r in results):
        raise SystemExit("Chunk invariance regression")
if __name__=="__main__":
    main()
