# Offline sample interface v0.4 — research prototype

The adapter consumes IQ16 little-endian captures with one/two interleaved lanes, explicit rate (7.68/15.36/30.72 MS/s), lane selection and bounded chunks. Each capture starts fresh; no discontinuous snapshots spliced. Original host16 assumes two lanes, incorrect for three fixtures. No device I/O; original decoder unchanged. Lab forces NTSC for the five NTSC recordings; real PAL and format-neutral standard selection remain open.

Compile: gcc -O2 -Wall -Wextra -I sdr research/lab/iq_decode.c sdr/fm_cvbs_demod.c -lm -o /tmp/iq_decode

Run: python3 research/lab/replay.py --decoder /tmp/iq_decode --output /tmp/replay.json

Counters: sample count, H/V-sync, returned fields, colour lock, colour lines, CPU time. Test 1024 vs 8192 chunk sizes across seven lanes. Counters do not measure image quality. Partial captures may have zero fields or V-sync. Further work: synthetic PAL/NTSC inputs with reference pixels, gaps/signal loss, timestamped chunk interface, independent snapshot decoder comparison, image metrics and display sink. License gate: baseline decoder ancestry unresolved; no release binaries.

Future contract: SampleBlock {format, rate_hz, lanes, sample_index, discontinuity, standard_hint, payload}; sink emits time-tagged rows/fields. Not deployed live interface.
