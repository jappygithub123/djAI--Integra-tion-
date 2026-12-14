# Cross-repository audit v0.2 — 2026-12-12

Scope: pinned source revisions in ../sources.json. Evidence is upstream documentation and selected source files, not a line-by-line audit or hardware reproduction. Checkout run 48972315554 passed at 40afc605018100fee4d915d8999dedef1b3d3104. No device tools executed.

## Evidence map (relative paths under research/upstream)

| Project | Evidence | Conclusion / constraint |
|---|---|---|
| OpenDJI | sdr/README.md | G3/N3 Sparrow2 transport and freestanding decoder; no ZV900/901 RF proof |
| djAI | README.md, sdr/fm_cvbs_demod.h, sdr/analog_offline.c | G3 10 MHz reported 59–60 updates/s and ~33 ms glass-to-glass; 20 MHz performance not established; offline API accepts I/Q and phase |
| goggles-v2-analog-sdr | README.md:90–105, docs/FINDINGS.md | V2 0606, Cortex-A7; NTSC colour also implemented; ~13.4 full frame equivalents/s vs 58.5 screen updates/s; ~8% vertical NTSC crop; not G2 |
| goggles-bridge | docs/PROTOCOL.md, docs/LATENCY.md, README.md | stock Virtual Flight H.264 path; G2 tests 01.11/12/14; Integra bridge support documented in README; 10.3 ms Mac / 12.1 ms Windows monitor-to-lens medians measured on G2, not Integra |
| shramko-goggles-link | orchestrator/device_profiles.py, docs/wip/168-integra.md | distinct receiver/bridge identities; actual ZV901 A/B run on Dec 11; PC-side throughput improved, picture and lens latency NOT observed in that run |
| shramko-analog-fpv-link | demod/data/README.md, demod/cvbs_snap/README.md, demod/stream/README.md | real G3 IQ samples, snapshot decoder, proposed streaming contracts; snapshot 4–7 updates/s, latency modeled not measured; no ZV901 RF proof |
| goggles2-android-bridge | docs/reviews/2026-12-12-streaming-decoder-latency.md | external RTL8812BU + phone PAL test; 20–35 ms estimate only, not lens latency; GPL decoder provenance |
| goggles3-analog | README.md | external Wi-Fi dongle/Mac/G3, reported ~6 ms decoded frame-to-goggles, 46.6 ms loop-test median; not native Integra |
| free-visor-research | README.md | G3 internal colour test bars; ~58.1 pictures/s reported for v2.6; no real FPV camera tried at pinned README; license alert below |
| wtfos | README.md | explicitly excludes G2, Integra, G3 from planned support; legacy reference only |
| toolya | README.md | G3 only; no verified Integra support |

## RF vs display

G2 and Integra share evidence of an E3T identity and stock USB video protocol. This does not establish a common RF chip, memory layout, system access or panel ABI. P1 remains a working hypothesis for Integra, not measured here. No port of Sparrow2 firmware, device recovery code, system hooks or root tooling is justified yet.

The V2 bottleneck is acquisition and memory transfer, not only DSP: its upstream reports ~60 us copying vs ~63.5 us video line period, ~135 us total per decoded line. Distinguish field/row coverage from display refresh. G3 results cannot be transferred to G2/Integra without measurements.

Shramko Integra PC A/B: baseline 43.37/51.47 fps vs experimental 68.02/63.82 fps; FFmpeg CPU 146/147.8% vs 6.3/5.4%. No observation of image or optical latency in that run. Preserve this distinction in future reports.

## Offline lab and interoperability

Use MIT baseline decoder in sdr/fm_cvbs_demod.c and existing synthetic tests first. The five Shramko real NTSC captures are CC BY 4.0, separately from AGPL code. Keep in upstream; verify hashes, sizes and layout; don't copy AGPL source into MIT runtime. Single-lane signed LE16 I/Q uses 4 bytes per sample; dual-lane uses 8. Existing analog_offline host16 expects dual-lane only, so direct single-lane input would silently drop half the sample positions and corrupt timing. Need a format-aware adapter; no concatenation of disjoint snapshots. These are partial fields, so no complete-field lock is required for fixture validation. s4_3 is a negative/overloaded case, not a timing reference. Use explicit sample rate, lane, discontinuity, standard, provenance and quality metadata.

Future independent sample interface: sample format, rate, lane count, monotonic sample index, discontinuity flags; decoder consumes only normalized data and emits timestamped rows/fields. Separate display sink, recording and receiver-specific code. This is design only.

## Licensing gate (release blocker)

Free Visor README explicitly attributes AnalG3N v9.1 as GPL-3.0-or-later, older files MIT. djAI root LICENSE and README claim MIT while claiming v9.1 ancestry. This is a credible conflict signal, not a legal finding; verify exact AnalG3N revision and file-level provenance before binary redistribution or changing license. Codeberg still unverified. Keep all existing notices and submodule licenses. No release, no copied GPL/AGPL implementation, no relicense until review. Record file hashes and origins for baseline decoder, menu, display, hooks and bundled payload. Seek author clarification if needed. CC BY fixtures require attribution even when redistributed separately.

## Next gates

- v0.2: documentation and fixture integrity test, own baseline host DSP tests; no device contact.
- v0.3: hardware/firmware atlas with evidence grade; source or physical confirmation of RF silicon and transport for each ZV900/ZV901.
- v0.4: independent offline format adapter and comparative metrics (sync/line coverage, chroma, gaps, runtime) with real and synthetic inputs. Avoid mixing license domains.
- v0.5: controlled bench only after identity, recovery and RX-only review. Do not equate any current result with flight readiness.

## Follow-up · 2026-12-14

The Git history contains the v9.1 ancestor [727a17f](https://github.com/jappygithub123/djAI--Integra-tion-/tree/727a17f4c832865f65dd27ced2cec5f99b43b50b). Its LICENSE and README both identify MIT. This primary snapshot qualifies the conflicting third-party statement above. Later file changes, bundled binaries and third-party notices still need separate provenance checks before redistribution.
