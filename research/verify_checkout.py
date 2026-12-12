#!/usr/bin/env python3
"""Verify the locked research library, without running any upstream code."""
import argparse
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def git(*args, cwd=ROOT):
    return subprocess.check_output(["git", "-C", str(cwd), *args], text=True).strip()

def verify(metadata_only=False):
    registry = json.loads((ROOT / "research/sources.json").read_text())
    if registry["schema"] != 1 or not registry["sources"]:
        raise ValueError("Invalid source registry")
    expected = {}
    for entry in registry["sources"]:
        path = entry["path"]
        if not re.fullmatch(r"research/upstream/[A-Za-z0-9._-]+", path) or path.rsplit("/", 1)[-1] in (".", ".."):
            raise ValueError(f"Invalid source path: {path}")
        if path in expected or not re.fullmatch(r"[a-f0-9]{40}", entry["commit"]):
            raise ValueError(f"Duplicate path or invalid commit: {path}")
        if not re.fullmatch(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+\.git", entry["url"]):
            raise ValueError(f"Unexpected URL: {path}")
        expected[path] = entry
    links = {}
    for line in git("ls-tree", "-r", "HEAD").splitlines():
        meta, path = line.split("\t", 1)
        mode, kind, sha = meta.split()
        if mode == "160000":
            links[path] = sha
    if set(links) != set(expected):
        raise ValueError("Gitlinks differ from source registry")
    paths = git("config", "-f", ".gitmodules", "--get-regexp", r"^submodule\..*\.path$").splitlines()
    if len(paths) != len(expected) or {line.split(None, 1)[1] for line in paths} != set(expected):
        raise ValueError(".gitmodules paths differ from registry")
    for path, entry in sorted(expected.items()):
        if links[path] != entry["commit"]:
            raise ValueError(f"Gitlink mismatch: {path}")
        for key in ("path", "url"):
            wanted = path if key == "path" else entry["url"]
            if git("config", "-f", ".gitmodules", "--get", f"submodule.{path}.{key}") != wanted:
                raise ValueError(f"Submodule {key} mismatch: {path}")
        if not metadata_only:
            directory = ROOT / path
            if Path(git("rev-parse", "--show-toplevel", cwd=directory)).resolve() != directory.resolve():
                raise ValueError(f"Submodule not initialized: {path}")
            if git("rev-parse", "HEAD", cwd=directory) != entry["commit"]:
                raise ValueError(f"Checkout mismatch: {path}")
            if git("status", "--porcelain", "--untracked-files=normal", cwd=directory):
                raise ValueError(f"Dirty checkout: {path}")
            if not any((directory / f).is_file() for f in ("LICENSE", "LICENSE.md", "LICENSE.txt", "COPYING")):
                raise ValueError(f"Missing root license: {path}")
        print(f"OK {'metadata' if metadata_only else 'checkout'} {path} {entry['commit']}", flush=True)
    print(f"Verified {len(expected)} sources; no upstream code executed.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--metadata-only", action="store_true")
    args = parser.parse_args()
    try:
        verify(args.metadata_only)
    except (ValueError, KeyError, OSError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"ERROR: {exc}\n")
