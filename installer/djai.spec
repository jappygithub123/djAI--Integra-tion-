# -*- mode: python ; coding: utf-8 -*-
"""Package only the read-only research UI and demo assets."""
import os
from pathlib import Path

SPEC_DIR = Path(SPECPATH).resolve()          # installer/
REPO = SPEC_DIR.parent


def collect(src_rel, dest_prefix):
    """(file, dest-dir) tuples for every file under REPO/src_rel, skipping
    binaries/caches we don't want in the app."""
    out, base = [], REPO / src_rel
    for root, dirs, files in os.walk(base):
        dirs[:] = [d for d in dirs
                   if d not in ("__pycache__", "bin", ".git")]
        for f in files:
            if f.endswith((".pyc", ".pyo", ".exe")) or f == ".DS_Store":
                continue
            full = Path(root) / f
            rel = full.relative_to(base)
            dest = str((Path(dest_prefix) / rel).parent)
            out.append((str(full), dest))
    return out


# Research builds do not ship device tools, drivers or firmware payloads.
datas = collect("installer/assets", "installer/assets")
binaries = []

a = Analysis(
    ["djai_app.py"],
    pathex=[str(SPEC_DIR)],          # find djai_installer, deps
    binaries=binaries,
    datas=datas,
    hiddenimports=["research_guard"],
    hookspath=[], runtime_hooks=[], excludes=["numpy", "pytest"],
    noarchive=False,
)
pyz = PYZ(a.pure)

exe = EXE(
    pyz, a.scripts, [], exclude_binaries=True,
    name="djAI", console=False, target_arch="arm64",
    codesign_identity=None, entitlements_file=None,
)
coll = COLLECT(exe, a.binaries, a.datas, name="djAI")

app = BUNDLE(
    coll,
    name="djAI.app",
    icon=str(REPO / "installer" / "assets" / "djai.icns"),
    bundle_identifier="local.integra.research",
    info_plist={
        "CFBundleName": "djAI",
        "CFBundleDisplayName": "djAI",
        "CFBundleShortVersionString": "0.5.1",
        "NSHighResolutionCapable": True,
        "LSMinimumSystemVersion": "11.0",
    },
)
