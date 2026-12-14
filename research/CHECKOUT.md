# Research base verification — 2026-12-12

All 11 pinned upstream GitHub source trees were retrieved through the GitHub API. This is metadata inspection, not a local clone, code review, build, or hardware test. All returned non-truncated trees and a root LICENSE entry. No nested gitlinks were reported in these snapshots. Counts below are Git blobs, not guaranteed code files (may include images and binary assets).

| Source | Blob count |
|---|---:|
| OpenDJI | 415 |
| djAI | 365 |
| goggles-v2-analog-sdr | 13 |
| goggles-bridge | 157 |
| shramko-goggles-link | 1008 |
| shramko-analog-fpv-link | 700 |
| goggles2-android-bridge | 152 |
| wtfos | 22 |
| toolya | 60 |
| free-visor-research | 432 |
| goggles3-analog | 42 |

Local environment: Git installed; DNS resolution for github.com and codeberg.org failed. A full checkout is therefore not verified locally. GitHub Actions workflow research-checkout.yml performs a real checkout and checks exact commits, clean worktrees, root license files and agreement between .gitmodules, gitlinks and sources.json. A passing run is required before marking checkout verified. No upstream scripts are executed. This does not establish license compatibility or flight readiness.

AnalG3N: Codeberg URL and API inaccessible; no fabricated commit. HaloOS public documentation confirms Integra roadmap; no verified source. GxVRX/fpvOS remain secondary-source references, not source imports. See references/README.md.

## Local checkout
From the research branch root:
```sh
python3 research/verify_checkout.py --metadata-only
git submodule update --init --jobs 4
python3 research/verify_checkout.py
```
Do not use --remote; do not run any upstream device tools. For a fresh checkout, use git clone --branch integra/research-v0.1 followed by the commands above. A clean research base is not a supported Integra analog runtime.

## Verification update · 2026-12-14

All eleven pinned checkouts passed local revision, worktree and root-license checks. The lab tests only require the Shramko Analog FPV Link and OpenDJI checkouts.
