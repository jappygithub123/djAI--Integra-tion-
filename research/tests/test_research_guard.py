"""Offline-only checks. Never launch an actual ADB process."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from installer import djai_installer as gui, installer as cli, research_guard as guard


ROOT = Path(__file__).resolve().parents[2]
ONLINE = "List of devices attached\nABC device product:unknown transport_id:7\n"
DEVICE = guard.Identity("ABC", "e3t_zv901", "01.09.00.00", "123")
READY = "=== djAI Standalone Session Ready ===\n[djai-active-now]"


def result(value):
    return subprocess.CompletedProcess([], 0, stdout=value)


class Identification(unittest.TestCase):
    def test_only_read_pinned_transport(self):
        with patch("subprocess.run", side_effect=map(result, [
            ONLINE, DEVICE.product, DEVICE.firmware, DEVICE.incremental, ONLINE
        ])) as run:
            self.assertEqual(guard.identify("adb", "ABC"), DEVICE)
            self.assertNotIn("ABC", DEVICE.describe())
            self.assertEqual([x.args[0] for x in run.call_args_list], [
                ["adb", "devices", "-l"],
                *[["adb", "-t", "7", "shell", "getprop", key] for key in
                  ("ro.product.device", "ro.dji.build.version", "ro.build.version.incremental")],
                ["adb", "devices", "-l"]])

    def test_refuse_ambiguous_offline_missing_transport_and_wrong_serial(self):
        for listing, serial in [(ONLINE + "ABC2 offline transport_id:9", None),
                                (ONLINE + "ABC2 device transport_id:8", "ABC"),
                                (ONLINE.replace("ABC device", "ABC unauthorized"), None),
                                (ONLINE.replace("transport_id:7", ""), None),
                                (ONLINE, "DEF"), ("", None)]:
            with self.subTest(listing=listing), patch("subprocess.run", return_value=result(listing)) as run:
                with self.assertRaises(guard.Refused):
                    guard.identify("adb", serial)
                self.assertEqual(run.call_count, 1)

    def test_reconnect_and_unknown_device(self):
        for product, fw, last in [(DEVICE.product, "1", ONLINE.replace(":7", ":9")),
                                  ("phone", "1", ONLINE), (DEVICE.product, "", ONLINE)]:
            with patch("subprocess.run", side_effect=map(result, [ONLINE, product, fw, "123", last])):
                with self.assertRaises(guard.Refused):
                    guard.identify("adb")

    def test_no_deployment_authorized(self):
        atlas = json.loads((ROOT / "research/atlas/devices.json").read_text())
        self.assertTrue(all(d["deployment_authorized"] is False for d in atlas["devices"]))
        self.assertEqual(set(guard.MODELS), {"e3t_" + d["id"] for d in atlas["devices"]
                                              if d["id"].startswith("zv")})

    def test_research_cli_rejects_changes_before_device_discovery(self):
        for args in [[], ["--uninstall"], ["--recover"], ["--dry-run"], ["--menu"],
                     ["--restore-backup"], ["--yes"], ["--status", "--reinstall"],
                     ["--selftest", "--status"], ["--skip-fw-check"]]:
            with patch.object(sys, "argv", ["installer.py"] + args), patch("sys.stderr"), \
                    patch("subprocess.run") as run, self.assertRaises(SystemExit) as exc:
                cli.main()
            self.assertNotEqual(exc.exception.code, 0)
            run.assert_not_called()


class Backups(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def save(self, data=b"original", name="first"):
        path = guard.backup_root(DEVICE, self.root) / name / guard.STOCK
        path.parent.mkdir(parents=True)
        path.write_bytes(data)
        guard.record_backup(DEVICE, path)
        return path

    def test_automatic_and_explicit_selection(self):
        path = self.save()
        self.assertEqual(guard.select_backup(DEVICE, root=self.root), (b"original", path))
        for key, value in [("serial", "DEF"), ("product", "e3t_zv902"),
                           ("firmware", "02"), ("incremental", "456")]:
            other = guard.Identity(**{**vars(DEVICE), key: value})
            for explicit in [path, None]:
                with self.assertRaises(guard.Refused):
                    guard.select_backup(other, explicit, self.root)

    def test_corruption_or_missing_metadata(self):
        path = self.save()
        path.write_bytes(b"modified")
        with self.assertRaises(guard.Refused):
            guard.select_backup(DEVICE, root=self.root)
        path.with_name("identity.json").unlink()
        with self.assertRaises(guard.Refused):
            guard.select_backup(DEVICE, path, self.root)

    def test_repeated_backup_and_conflict(self):
        path = self.save()
        self.save(name="duplicate")
        self.assertEqual(guard.select_backup(DEVICE, root=self.root)[0], b"original")
        self.save(b"different", "other")
        with self.assertRaises(guard.Refused):
            guard.select_backup(DEVICE, root=self.root)
        self.assertEqual(guard.select_backup(DEVICE, path, self.root)[0], b"original")

    def test_payload_not_accepted_after_edit(self):
        here = self.root / "payload"
        shutil.copytree(cli.PAYLOAD_DIR, here)
        with patch.object(cli, "PAYLOAD_DIR", here):
            (here / "bg/djai_sharkskin.jpg").write_bytes(b"wrong")
            with self.assertRaises(SystemExit):
                cli.verify_local_payload()


class Launcher(unittest.TestCase):
    def test_status_ui_does_not_open_legacy_interface(self):
        with patch.object(gui, "DEMO", False), patch.object(gui, "research_window") as window:
            self.assertIs(gui.build_gui(), window.return_value)

    def test_failure_overrides_markers(self):
        self.assertTrue(gui.activation_confirmed(READY, 0))
        self.assertFalse(gui.activation_confirmed(READY, 42))
        self.assertFalse(gui.activation_confirmed("[djai-active-now]", 0))
        self.assertFalse(gui.classify("ramtest", READY, 42)[0])
        self.assertFalse(gui.classify("ramtest", "not ready", 0)[0])

    def test_ram_modes_never_call_adb(self):
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "attempt"
            for mode in [[], ["--stop"], ["--status"], ["--no-ui"]]:
                result = subprocess.run(["bash", "sdr/odji_analog_start.sh", *mode],
                                        env={**os.environ, "ADB": f"touch {marker}"},
                                        cwd=ROOT, capture_output=True)
                self.assertEqual(result.returncode, 4)
                self.assertFalse(marker.exists())

    def test_start_exit_code_survives_shell(self):
        with tempfile.TemporaryDirectory() as tmp:
            home = Path(tmp)
            (home / "sdr").mkdir()
            (home / "sdr/odji_analog_start.sh").write_text("echo MockFailure; exit 42\n")
            for name, body in [("adb", "echo device"), ("sleep", "exit 0")]:
                stub = home / name
                stub.write_text("#!/bin/sh\n" + body + "\n")
                stub.chmod(0o700)
            r = subprocess.run(["/bin/sh", "-c", gui.STEPS["auto_connect"]["seq"][-1]],
                               cwd=tmp, env={"PATH": tmp}, capture_output=True, text=True)
            self.assertEqual(r.returncode, 42, r)
            self.assertNotIn("[djai-active-now]", r.stdout)
