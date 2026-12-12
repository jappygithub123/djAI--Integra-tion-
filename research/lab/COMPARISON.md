# Decoder comparison and signal simulation v0.4.1–0.4.2

Independent host binaries only: existing djAI decoder and pinned Shramko AGPL snapshot executable; not linked together. OpenDJI host tests generate PAL reference and I/Q, baseline djAI host tests generate NTSC reference and I/Q. No device I/O, no transmitter, no firmware hooks, no release binaries. License provenance for the existing djAI baseline remains a release blocker.

Real data: seven individual receive lanes plus four dual-lane MRC/diversity snapshot experiments. Each file/mode is independent. djAI compares exact RGB raster and counters at two chunk sizes. Snapshot exports grayscale plus pulse/row coverage. Do not equate H-sync counts with rendered rows. No real-data reference image, no full-field or real PAL claim.

Synthetic: NTSC and PAL, original plus deterministic added AWGN (20/10 dB relative to already noisy signal) and zero-signal mutes of 1/4/6 ms (not dropped samples). Fixed geometry luma PSNR and chroma-error proxy relative to generated reference. Metrics are diagnostic; no quality threshold for stressed cases yet. Neither host CPU nor source signal duration is optical latency. Existing synthetic upstream suites gate generation. PNGs and JSON reports in CI artifact; raw IQ and binaries not uploaded.

Next: inspect images, calibrate quality thresholds; implement explicit discontinuity contract and recovery tests; add actual PAL recording if available; hardware evidence gate remains ZV900/ZV901 radio identity and transport.
