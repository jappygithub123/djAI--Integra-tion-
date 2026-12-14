#!/usr/bin/env python3
"""Compare host decoder outputs, without linking the separate license domains."""
import argparse
import array
import hashlib
import json
import math
import os
from pathlib import Path
import random
import re
import struct
import subprocess
import sys
import tempfile
import zlib

from quality import check_real, check_synthetic, measure_rows, require_inventory

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read_pnm(path):
    raw=path.read_bytes()
    m=re.match(rb"(P[56])\s+(\d+)\s+(\d+)\s+255\n",raw)
    if not m: raise ValueError(f"Bad PNM header: {path}")
    w,h=map(int,m.groups()[1:]); channels=3 if m[1]==b"P6" else 1
    data=raw[m.end():]
    if w<1 or h<1 or len(data)!=w*h*channels: raise ValueError(f"Bad PNM size: {path}")
    return w,h,channels,data
def png(path,im):
    w,h,c,data=im
    def block(tag,payload):
        return struct.pack(">I",len(payload))+tag+payload+struct.pack(">I",zlib.crc32(tag+payload))
    stride=w*c
    scan=b"".join(b"\0"+data[i:i+stride] for i in range(0,len(data),stride))
    path.write_bytes(b"\x89PNG\r\n\x1a\n"+block(b"IHDR",struct.pack(">IIBBBBB",w,h,8,2 if c==3 else 0,0,0,0))+block(b"IDAT",zlib.compress(scan))+block(b"IEND",b""))
def invoke(cmd,env=None):
    return subprocess.check_output([str(x) for x in cmd],text=True,env=env,timeout=60)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def decode(binary,source,rate,lanes,lane,chunk,std,out):
    out.unlink(missing_ok=True)
    r=json.loads(invoke([binary,source,rate,lanes,lane,chunk,std,out]))
    if r["samples"]!=source.stat().st_size//(4*lanes): raise ValueError("Sample count mismatch")
    im=read_pnm(out)
    if im[:3]!=(640,288 if std=="PAL" else 240,3): raise ValueError("Wrong baseline raster")
    observed = measure_rows(im)
    if observed != r.get("contrast_rows"):
        raise ValueError("Contrast count missing or inconsistent with exported pixels")
    r["image_sha256"]=digest(out)
    return r
def ref_crop(path,w,h):
    iw,ih,c,b=read_pnm(path)
    if c!=3 or iw<w or ih<h: raise ValueError("Bad reference")
    return (w,h,3,b"".join(b[y*iw*3:y*iw*3+w*3] for y in range(h)))
def score(ref,got):
    w,h,c,a=ref; gw,gh,gc,b=got
    if (w,h,c)!=(gw,gh,gc) or c!=3: raise ValueError("Mismatched geometry")
    sy=sc=0.;n=0
    for y in range(12,h-12):
        for x in range(20,w-20):
            i=(y*w+x)*3
            dr,dg,db=(a[i+k]-b[i+k] for k in range(3))
            dy=.299*dr+.587*dg+.114*db
            sy+=dy*dy
            sc+=(abs(dr-dy)+abs(db-dy))/2
            n+=1
    return {"luma_psnr_db":round(10*math.log10(255**2/(sy/n)),3) if sy else 99.0,
            "chroma_proxy_mae_8bit":round(sc/n,3)}
def stress(source,target,mode,rate):
    # Source is a synthetic dual-lane little-endian fixture, lane 0 only.
    v=array.array("h");v.frombytes(source.read_bytes())
    if sys.byteorder!="little":v.byteswap()
    if len(v)%4:raise ValueError("Malformed synthetic fixture")
    v=array.array("h",(z for i in range(0,len(v),4) for z in v[i:i+2]))
    n=len(v)//2;rng=random.Random(8317);clips=0
    if mode.startswith("awgn"):
        db=int(mode[4:]);power=sum(x*x for x in v)/len(v)
        sigma=math.sqrt(power/10**(db/10))
        for i,x in enumerate(v):
            y=round(x+rng.gauss(0,sigma));clips+=not -32768<=y<=32767
            v[i]=max(-32768,min(32767,y))
    elif mode.startswith("mute"):
        span=round(rate*int(mode[4:])/1000)
        start=n//2-span//2
        if start<0 or start+span>n:raise ValueError("Mute range")
        v[2*start:2*(start+span)]=array.array("h",[0])*(2*span)
    elif mode!="original":raise ValueError(mode)
    if sys.byteorder!="little":v.byteswap()
    target.write_bytes(v.tobytes())
    return clips
def verified_pair(binary, source, fixture, lane, directory):
    images = [directory / f"{source.stem}-rx{lane}-{chunk}.ppm" for chunk in (1024, 8192)]
    try:
        runs = [decode(binary, source, fixture["rate_hz"], fixture["lanes"], lane,
                       chunk, fixture["standard"], dst)
                for chunk, dst in zip((1024, 8192), images)]
        a, b = runs
        if {k:v for k,v in a.items() if k != "cpu_ms"} != {k:v for k,v in b.items() if k != "cpu_ms"}:
            raise ValueError(f"Chunk raster/counter mismatch {source.name} lane {lane}")
        verdict = check_real(source.name, lane, a)
        return runs, read_pnm(images[0]), verdict
    finally:
        for path in images:
            path.unlink(missing_ok=True)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--baseline",required=True,type=Path)
    p.add_argument("--snapshot",required=True,type=Path)
    p.add_argument("--synthetic",required=True,type=Path)
    p.add_argument("--out",required=True,type=Path)
    args=p.parse_args()
    out=args.out;out.mkdir(parents=True,exist_ok=True)
    m=json.loads((HERE/"fixtures.json").read_text())
    base=ROOT/"research/upstream/shramko-analog-fpv-link"/m["source_path"]
    require_inventory(m["fixtures"])
    rows=[];synthetic=[]
    for f in m["fixtures"]:
        src=base/f["file"]
        if digest(src)!=f["sha256"]:raise ValueError("Fixture changed")
        stem=src.stem
        for lane in range(f["lanes"]):
            key=f"{stem}-rx{lane}"
            runs, im, verdict = verified_pair(args.baseline, src, f, lane, out)
            png(out/f"{key}-djai.png", im)
            rows.append({"capture":stem,"mode":str(lane),"decoder":"djai","metrics":runs[0],
                         "chunk_image_equal":True, "quality":verdict})
        for mode in (["0","1","mrc","div"] if f["lanes"]==2 else ["0"]):
            dst=out/f"{stem}-{mode}-snapshot.pgm"
            log=invoke([args.snapshot,dst,src,"pair" if f["lanes"]==2 else "single"],env=dict(os.environ,LANE=mode,FS_AUTO="1"))
            match=re.search(r"fs=(\d+).*?H=(\d+).*?vref=(\d+).*?lines=(-?\d+) rej=(\d+)",log)
            filled=re.search(r"field rows filled (\d+)/(\d+)",log)
            if not match or not filled:raise ValueError(f"Unexpected snapshot output: {log}")
            fs,hs,vref,lines,rej=map(int,match.groups());n,h=map(int,filled.groups())
            im=read_pnm(dst)
            if im[:3]!=(640,h,1) or not 0<=n<=h:raise ValueError("Bad snapshot raster")
            if n and fs != f["rate_hz"]:
                raise ValueError(f"Snapshot rate mismatch on active rows: {stem} {mode}")
            if stem in ("s8_1","s8_6") and (n < 120 or max(im[3])-min(im[3]) < 24):
                raise ValueError(f"Blank or incomplete reference decoder output: {stem}")
            png(dst.with_suffix(".png"),im);dst.unlink()
            rows.append({"capture":stem,"mode":mode,"decoder":"shramko_snapshot","metrics":{"detected_rate_hz":fs,"rate_matches_metadata":fs==f["rate_hz"],"h_pulses":hs,"vref":vref,"lines_written":lines,"lines_rejected":rej,"unique_rows":n,"field_rows":h}})
    with tempfile.TemporaryDirectory() as directory:
        work = Path(directory)
        for std in ("NTSC","PAL"):
            src=args.synthetic/f"{std.lower()}.iq"
            ref=ref_crop(args.synthetic/("ntsc-quad.ppm" if std=="NTSC" else "pal-ref.ppm"),640,240 if std=="NTSC" else 288)
            png(out/f"{std.lower()}-reference.png",ref)
            for mode in ("original","awgn20","awgn10","mute1","mute4","mute6"):
                tmp=work/"stress.iq"
                clips=stress(src,tmp,mode,15360000)
                dst=out/f"{std.lower()}-{mode}.ppm"
                r=decode(args.baseline,tmp,15360000,1,0,8192,std,dst)
                im=read_pnm(dst);r.update(score(ref,im))
                png(dst.with_suffix(".png"),im);dst.unlink();tmp.unlink()
                check_synthetic(std, mode, r)
                synthetic.append({"standard":std,"case":mode,"added_noise_clipped_values":clips,"metrics":r})
    report={"schema":2,"real_capture_source":m["source"],"source_commit":m["commit"],"capture_license":m["license"],"attribution":m["attribution"],"real":rows,"synthetic":synthetic,"limitations":"Real inputs are partial fields, no pixel ground truth. Snapshot grayscale and baseline RGB have different row counters; no direct PSNR or quality ranking. Synthetic added AWGN is relative to already noisy input, mute preserves timing and is not a missing-sample gap. Fixed crop PSNR and chroma proxy are diagnostics, not calibrated colour fidelity. Host CPU is not goggles latency."}
    (out/"report.json").write_text(json.dumps(report,indent=2)+"\n")
    (out/"ATTRIBUTION.txt").write_text(m["attribution"]+"\nhttps://github.com/"+m["source"]+"/tree/"+m["commit"]+"/demod/data\nCC BY 4.0: https://creativecommons.org/licenses/by/4.0/\nDecoded/converted images derived from the recordings; synthetic inputs generated by djAI and OpenDJI host tests. No binaries or raw IQ redistributed.\n")
    for r in rows:print("REAL",json.dumps(r))
    for r in synthetic:print("SYNTH",json.dumps(r))
    print("Comparison complete; no hardware claim.")
if __name__=="__main__":main()
