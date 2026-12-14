# Integra research changes

## 0.5.1 · 2026-12-14

- Short offline recordings now test eight initial line phases. The adapter ranks independent passes by colour lines and horizontal sync. It records the selection and total CPU cost. Continuous synthetic tests use one pass.
- Exact zero mutes advance the timeline without creating sync pulses. Long mutes clear stale imagery. New checks reject black frames, inconsistent pixels, missing recordings, shifted test patterns and invented sync on silence.
- Replay and comparison use the same pair of raster and counter checks. JSON schema 2 adds contrast, phase selection, mute counters and per-lane verdicts.

## 0.5.0 · 2026-12-14

- Only explicit read-only identification and the offline self-test are offered by the research entry points. The existing G3 UI is demo-only. The guided sequence preserves failure codes. Legacy G3 deployment stays on its original branch.
- The package no longer fetches a moving external branch. The checkout verifies all 35 inherited payload files against a SHA-256 inventory. The inventory detects drift relative to this Git revision and does not authenticate the original build.
- The offline backup policy uses a durable per-device and per-build directory under `~/.djai/backups`. It validates metadata and SHA-256 before selection, including explicit paths. Old backups remain untouched. Unverified, missing or conflicting backups cannot be selected automatically. This policy has only been exercised on simulated data. Device backup and restore are disabled.
- The device tests use simulated transports. Neither a device integration nor a flight test is implied.
