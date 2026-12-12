# Hardware and firmware atlas v0.3

Evidence inventory only. Firmware entries are tested scopes, not downgrade advice or an allowlist. Upstream paths relative to research/upstream.

| Model | Host | RF | Tested scope |
|---|---|---|---|
| DJI FPV Goggles V1 (v1) | unknown | unknown | WTFOS legacy compatibility 01.00.0606/0608; native SDR unverified |
| DJI FPV Goggles V2 (v2) | Cortex-A7 (one core online) | exact silicon unknown | gp150_01.00.0606; native analog PoC |
| DJI Goggles 2 (zv900) | E3T identity | P1 (secondary evidence) | 01.11/12/14.00.00 stock USB display; native RF unverified |
| DJI Goggles Integra (zv901) | E3T identity | unknown; P1 hypothesis | 01.09.00.00 reported stock USB display; native RF unverified |
| DJI Goggles 3 (zv902) | E3T ARM64 | Sparrow2 (upstream) | 01.00.1400 OpenDJI; 01.00.1600 djAI |
| DJI Goggles N3 (zv300) | E3T ARM64 | Sparrow2 (upstream) | 01.00.0900 OpenDJI |

Official specs: https://www.dji.com/goggles-integra ; https://store.dji.com/selection/goggles-2-vs-goggles-integra ; https://www.dji.com/goggles-3/specs ; https://www.dji.com/global/goggles-n3/specs . G2/Integra have dual 1080p micro-OLED up to 100 Hz, which does not establish a common display ABI. P1 evidence for G2: https://fpvwiki.co.uk/dji-goggles-2 . FCC photo entry points (not inspected): https://fccid.io/SS3-RCDS1821/Internal-Photos/Internal-Photos-6019053 and https://fccid.io/SS3-RCDS1322/Internal-Photos/Internal-Photos-6299197 . G2/Integra exact RF silicon, internal transport, sustained sample throughput and recovery remain unverified. Never apply G3/N3 radio payloads to those devices. HaloOS preview is not a verified public native receiver. No hardware tested by this project.
