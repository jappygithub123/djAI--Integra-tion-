# Offline picture checks · 0.5.1

The [comparison workflow](../../.github/workflows/research-comparison.yml) builds separate host binaries. djAI generates the NTSC reference and OpenDJI generates PAL. The independent Shramko snapshot decoder runs on the real recordings. Reports contain images and JSON. No decoder binaries are published.

## Local measurements on 2026-12-14

| Case | Previous adapter | 0.5.1 |
|---|---:|---:|
| s8_1, horizontal sync events | 9 | 170 |
| s8_1, rows with visible contrast | 0 | 139 |
| 50 ms all-zero NTSC, field events | 4 | 0 |
| 50 ms all-zero NTSC, vertical sync events | 5 | 0 |
| NTSC original, end-raster luma PSNR | 22.93 dB | 22.93 dB |
| NTSC 4 ms mute, end-raster luma PSNR | 7.15 dB | 22.93 dB |
| NTSC 6 ms mute, end-raster luma PSNR | 7.64 dB | 22.93 dB |
| PAL original, end-raster luma PSNR | 19.65 dB | 19.65 dB |

The audit counted two rows with any nonzero pixel in the old s8_1 image. Neither row reached the new contrast threshold. These real recordings cover only parts of fields and have no ground-truth reference image.

## Limits

Runs of at least 16 consecutive complex zeros are treated as sampled mutes. The adapter advances line timing without inferring sync from silence. At half a nominal field it resets the decoder. This applies only to the host IQ adapter. A missing block or noisy RF loss requires a separate test. The synthetic pattern repeats, so the final raster cannot measure recovery time or confirm that every intervening field was fresh.

The twelve synthetic cases cover both standards, original signal, deterministic additional noise at 20 and 10 dB, and 1, 4 and 6 ms mutes. [Quality thresholds](quality.py) are conservative regression limits for these particular fixtures. PAL colour fidelity remains limited. Real PAL samples, explicit gap timestamps, changing test patterns and optical latency measurements are still missing.
