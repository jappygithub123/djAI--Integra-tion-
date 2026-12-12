# Central upstream research library

Snapshot: 2026-12-12. Focus: DJI Goggles 2 (ZV900) and Integra (ZV901); preserve G3/N3 baseline. Legacy V1/V2 are reference only.

This directory is a collection of separate projects, not a combined runtime. No device scripts are invoked. The source registry records immutable commits and repository-reported licenses; actual file-level licensing must be checked before copying code or distributing binaries. Do not mix GPL/AGPL code into the MIT application without a compatibility review. Preserve all upstream attribution and notices. No vendor firmware dumps or closed-source binaries are imported.

## Fetch the pinned sources

From the root of the research branch, run `git submodule update --init` to populate the eleven top-level reference repositories. Nested submodules, build dependencies, and LFS files are not guaranteed and should be reviewed independently. Do not run installers or firmware scripts from these references. The parent commit records gitlinks, not copied source files; network access to upstream is required for a fresh checkout. No upstream auto-updates; review and deliberately repin.

| Project | Focus | Reported license | Commit |
|---|---|---|---|
| [OpenDJI](upstream/OpenDJI) | G3/N3 radio and SDR | MIT | `aa0a9dd46bb9183986c0ea49fc985afdfff99fea` |
| [djAI](upstream/djAI) | Baseline of this fork; attribution and future diff reference | MIT | `732f192f01993d1456952cf0c98ae3b27aca5a25` |
| [goggles-v2-analog-sdr](upstream/goggles-v2-analog-sdr) | Legacy radio research; not ZV900 | MIT | `204e5418c62460825339345a696f5aaddae1787d` |
| [goggles-bridge](upstream/goggles-bridge) | Stock ZV900/ZV901 USB display | GPL-3.0 | `f15306426c0ba063daec9acf4dfdcf4538f5be69` |
| [shramko-goggles-link](upstream/shramko-goggles-link) | USB display | AGPL-3.0 | `5a1ec4819d88f7520b40f46dc26af7bfd0e1ba50` |
| [shramko-analog-fpv-link](upstream/shramko-analog-fpv-link) | Analog research | AGPL-3.0 | `09b26e9890ea73e4321f26b0a8c5cd393060c018` |
| [goggles2-android-bridge](upstream/goggles2-android-bridge) | External Android video input | GPL-3.0 | `c8832ef20cc725fd37340fe09a3e55912762e8ec` |
| [wtfos](upstream/wtfos) | Legacy mod framework | MIT | `f25c7502aeffa7312ca34a48680ac973713567e0` |
| [toolya](upstream/toolya) | G3 system diagnostics reference only | AGPL-3.0 | `62ad6ab50431ee711fc8c3356bfe6cfcd58458cf` |
| [free-visor-research](upstream/free-visor-research) | G3 alternative research | GPL-3.0 | `8ec6c49e28602724ab22cf16df1bf7c781427e12` |
| [goggles3-analog](upstream/goggles3-analog) | External Wi-Fi SDR reference; nested components may differ in license | AGPL-3.0 | `45129c358f4a3e908a0efc7e637a5506f576c60d` |

## Pending references

See [references/README.md](references/README.md). Never interpret a source reference as verified compatibility with ZV901.

## Priorities

1. Compare G2/Integra stock USB video paths.
2. Compare radio architecture evidence across legacy V2 and G3/N3; determine actual ZV900/ZV901 chips and transport before any device testing.
3. Evaluate FM/CVBS offline, then define common radio-source and display interfaces.
4. Keep model-specific firmware and recovery qualification separate. No runtime changes in this research snapshot.
