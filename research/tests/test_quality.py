"""Reproduce the audit failures without a device or any upstream checkout."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "research/lab"))
import compare
import quality


class RegressionChecks(unittest.TestCase):
    def test_recording_set_cannot_be_empty_or_duplicated(self):
        items = json.loads((ROOT / "research/lab/fixtures.json").read_text())["fixtures"]
        quality.require_inventory(items)
        for bad in [[], items[:-1], items + items[:1]]:
            with self.assertRaises(ValueError):
                quality.require_inventory(bad)

    def test_empty_picture_lies_about_counters(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            src = directory / "s8_1.iq"
            src.write_bytes(bytes(1024))
            f = dict(rate_hz=15360000, lanes=1, standard="NTSC")

            for reported in (0, 170):
                def faulty(cmd):
                    cmd[-1].write_bytes(b"P6\n640 240\n255\n" + bytes(640*240*3))
                    return json.dumps(dict(samples=256, fields=1, hsync=170, vsync=1,
                                           color_locked=1, contrast_rows=reported))

                with patch.object(compare, "invoke", faulty), self.assertRaises(ValueError):
                    compare.verified_pair("stub", src, f, 0, directory)

    def test_detect_roll_and_invalid_scores(self):
        m = dict(contrast_rows=225, fields=2, color_locked=1, muted_samples=61440,
                 luma_psnr_db=22.928, chroma_proxy_mae_8bit=20.935)
        quality.check_synthetic("NTSC", "mute4", m)
        for change in (dict(luma_psnr_db=7.154), dict(luma_psnr_db=float("nan")),
                       dict(muted_samples=0), dict(contrast_rows=0), dict(color_locked=0)):
            with self.assertRaises(ValueError):
                quality.check_synthetic("NTSC", "mute4", {**m, **change})

    def test_negative_controls_are_never_evidence(self):
        for name, lane in quality.CONTROLS:
            self.assertEqual(quality.check_real(name, lane, {}), "negative_control")

    def test_silence_and_chunk_edges(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            exe = d / "decoder"
            subprocess.run(["cc", "-O2", "-Wall", "-Wextra", "-I", "sdr", "research/lab/iq_decode.c",
                            "sdr/fm_cvbs_demod.c", "-lm", "-o", str(exe)], cwd=ROOT, check=True)
            source = d / "silent.iq"
            source.write_bytes(bytes(768000 * 4))
            for standard in ("NTSC", "PAL"):
                for block in (1024, 8191):
                    r = compare.decode(exe, source, 15360000, 1, 0, block, standard, d/"out.ppm")
                    self.assertEqual(r["muted_samples"], 768000)
                    for key in ("fields","hsync","vsync","color_locked","color_lines","contrast_rows"):
                        self.assertEqual(r[key], 0, key)
            # A 16-sample mute straddles the boundary. An isolated zero is normal.
            source.write_bytes(b"abcd"*1020 + bytes(64) + b"ab12"*1024 + bytes(4))
            for block in (1, 1024, 8192):
                r = compare.decode(exe, source, 15360000, 1, 0, block, "NTSC", d/"out.ppm")
                self.assertEqual(r["muted_samples"], 16)
