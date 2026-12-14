> **0.5.1 update** · The inherited G3 installer and RAM actions below are blocked in this research branch. See [current changes](../../research/CHANGELOG.md). Hardware assumptions remain unverified.

# Integra research v0.1 — 2026-12-12

Status: research only; no Integra RF, root, or device deployment support. Preserve main and upstream attribution. Do not execute G3/N3 scripts on ZV901.

## Evidence
- ZV901 / E3T: stock USB display demonstrated on 01.09.00.00: https://github.com/Ammaar-Alam/goggles-bridge
- Stock Virtual Flight display path also reported working: https://github.com/AndriiShramko/shramko-goggles-link
- G2 and Integra hardware photos and E3T/P1 architecture clue: https://fpvwiki.co.uk/dji-goggles-2 — exact Integra RF silicon and host transport remain unverified.
- HaloOS has G2 UI support, lists Integra on roadmap, and is investigating P1: https://halo.racecopter.io/
- G2 analog preview is not a released or independently confirmed native RF solution: https://fpvtopia.com/news/haloos-teases-analog-fpv-mode-for-dji-goggles-2/
- G3/N3 Sparrow2 architecture, not evidence for Integra: https://github.com/LAP87/OpenDJI/blob/main/findings/sdr/sparrow2-architecture.md
- G3-only toolya: https://github.com/grom-labs/toolya
- DJI specifications and release notes: https://www.dji.com/goggles-integra and https://www.dji.com/downloads/products/goggles-integra
- Current reported firmware 01.10.0000 (October 20, 2026); do not change firmware until actual unit is identified. 01.09.00.00 is a tested USB display version, not a root/RF compatibility claim.

## Audit
- installer/installer.py: EXPECTED_DEVICE is e3t_zv902. Device identity gate runs after the ADB acquisition path, which can select the first ADB device or attempt G3-specific USB operations. Missing hashes and overrides weaken firmware validation. Do not use this installer for Integra.
- sdr/odji_analog_start.sh: original start checks firmware with warning only; original stop may reset GPIO and services. Block unknown products before any start/stop actions.
- sdr/s2_ap_hook.c and sdr/build.sh: G3/N3-specific firmware layouts, Cortex-M7 binary targets. No ZV901 binary.
- sdr/s2_sdr_daemon.c: Sparrow2 USB protocol, framing, tuning and rendering coupled in one process. Separate RF source from FM/CVBS decoding.
- sdr/fm_cvbs_demod.{c,h}, analog_offline.c, dvr_mjpeg.h, dvr_mjdec.h: reuse as host-side modules first; validate input format, sample rates, performance and playback.
- mods/mods/display-hook and switch-aircraft: model-specific timings and Embedded Wizard offsets; matching 1080p OLED panels do not establish ABI equivalence.
- mods/manifest.toml: only G3/N3; do not enable ZV901 by adding a name alone.
- tools/safe-restore: existing partition map is G3/N3-specific; never assume it applies to ZV901.
- CI .github/workflows/test.yml: host tests only, not hardware qualification; current workflow omits this research branch from push triggers. Add dedicated tests later.
- License: preserve LAP87, yi5, SkinyShark and toolya notices; confirm exact upstream license at corresponding revisions before distributing binaries.

## Milestones / exit gates
M0: identify stock device + firmware through UI and host USB enumeration; record evidence without identifiers.
M1: independent stock Virtual Flight video test on Integra; no aircraft attached. Verify test pattern and latency separately from radio.
M2: offline firmware analysis / board identification; inventory AP/RF silicon, transport, sample formats and firmware hashes; no exploit or flash assumption.
M3: offline FM/CVBS playback and radio-neutral source interface; synthetic PAL/NTSC plus known-good recorded sample fixtures.
M4: only after model-specific evidence and recovery review, RX-only bench validation of data source and lock; no transmit, no flight, no persistence.
M5: live display integration and repeated stock-mode recovery, independent latency, PAL/NTSC, RF loss, thermal and DVR tests.
M6: packaging only after bench qualification, explicit firmware allowlist and validated rollback. No release claiming flight readiness before extended validation.

## First session
Record Settings/About firmware exactly; do not update or downgrade. Connect only the goggles (no aircraft, no unrelated ADB devices), open the stock Virtual Flight screen to test display separately. Use the existing stock bridge on its explicitly supported firmware only. Do not use djAI root, RAM, restore or uninstall buttons on Integra. Keep serials, MAC addresses, proprietary firmware and flight logs out of git.

Success criterion: demonstrate actual ZV901 radio evidence, not just USB video. Until then all native reception remains UNVERIFIED.
