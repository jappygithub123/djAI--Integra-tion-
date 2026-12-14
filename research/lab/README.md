# Offline decoder · 0.5.1

From the repository root, fetch only the recorded data project for quick replay.

```sh
python3 research/verify_checkout.py --metadata-only
git submodule update --init research/upstream/shramko-analog-fpv-link
python3 research/lab/verify_fixtures.py
gcc -O2 -Wall -Wextra -I sdr research/lab/iq_decode.c sdr/fm_cvbs_demod.c -lm -o /tmp/iq_decode
python3 research/lab/replay.py --decoder /tmp/iq_decode --output /tmp/replay.json
```

The adapter accepts signed little-endian IQ16, one or two interleaved lanes at 7.68, 15.36 or 30.72 MS/s. Every recording starts fresh. Partial snapshots shorter than one nominal field use eight independent line phases. No samples are removed or joined. The best-supported phase is ranked by colour-line count and then H-sync. Reported CPU time includes the phase search. This algorithm requires a seekable file.

All five recordings are NTSC. Each lane is decoded with 1,024 and 8,192 samples per block. The test compares counters and the RGB image digest. It independently counts rows with at least 24 luma codes of contrast in the middle 600 pixels. Sync and visible-content thresholds in [quality.py](quality.py) apply to four known usable lanes. Overload and a dead lane are negative controls. The remaining weak lane is diagnostic only. Noise can have contrast. Never infer good video from a single counter.

[Full comparison](COMPARISON.md) also uses a separate snapshot decoder and two synthetic test generators. No device access or bundled firmware is needed.
