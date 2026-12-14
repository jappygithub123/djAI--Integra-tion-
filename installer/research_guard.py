"""Read-only device identification and host backup policy for Integra research."""
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess

BLOCKED = "Research build: device changes disabled. Use --status or --selftest."
MODELS = {"e3t_zv900": "Goggles 2", "e3t_zv901": "Goggles Integra",
          "e3t_zv902": "Goggles 3", "e3t_zv300": "Goggles N3"}
BACKUPS = Path.home() / ".djai" / "backups"
STOCK = "gps.default.so.stock"


class Refused(ValueError):
    pass


@dataclass(frozen=True)
class Identity:
    serial: str
    product: str
    firmware: str
    incremental: str

    def __post_init__(self):
        if self.product not in MODELS:
            raise Refused("Unrecognized product. No action taken.")
        for value in (self.serial, self.firmware, self.incremental):
            if (not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._:-]{0,127}", value)
                    or value.lower() in {"unknown", "null", "none", "unauthorized"}):
                raise Refused("Missing or invalid identity data.")

    def metadata(self):
        return dict(product=self.product, firmware=self.firmware, incremental=self.incremental,
                    serial_sha256=hashlib.sha256(self.serial.encode()).hexdigest())

    def describe(self):
        return (f"{MODELS[self.product]} ({self.product}) · {self.firmware} "
                f"({self.incremental}) · read only · deployment disabled")


def identify(adb, expected_serial=None):
    """Pin reads to an existing ADB transport. Never enable, reconnect or elevate."""
    def read(*args):
        try:
            proc = subprocess.run([adb, *args], capture_output=True, text=True, timeout=5)
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise Refused("ADB unavailable or timed out.") from exc
        if proc.returncode:
            raise Refused("ADB read failed.")
        return proc.stdout.strip()

    def target():
        lines = read("devices", "-l").splitlines()
        if len(lines) != 2 or not lines[0].startswith("List of devices attached"):
            raise Refused("Exactly one online device is required.")
        parts = lines[1].split()
        ids = [p.split(":")[1] for p in parts if re.fullmatch(r"transport_id:[1-9][0-9]*", p)]
        if len(parts) < 3 or parts[1] != "device" or len(ids) != 1:
            raise Refused("Missing online transport.")
        if expected_serial is not None and parts[0] != expected_serial:
            raise Refused("Requested device is absent.")
        return parts[0], ids[0]

    serial, transport = target()
    values = [read("-t", transport, "shell", "getprop", key) for key in
              ("ro.product.device", "ro.dji.build.version", "ro.build.version.incremental")]
    if target() != (serial, transport):
        raise Refused("Connection changed during identification.")
    return Identity(serial, *values)


def backup_root(identity, root=BACKUPS):
    key = hashlib.sha256(json.dumps(identity.metadata(), sort_keys=True).encode()).hexdigest()
    return root / key


def record_backup(identity, path):
    if (path.name != STOCK or path.is_symlink() or path.parent.is_symlink()
            or not path.is_file() or not path.stat().st_size):
        raise Refused("Expected a regular stock backup.")
    meta = dict(identity.metadata(), schema=1, sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    # A missing or incomplete record never qualifies for restore.
    with path.with_name("identity.json").open("x", encoding="utf-8") as out:
        json.dump(meta, out, sort_keys=True)


def select_backup(identity, explicit=None, root=BACKUPS):
    """Only accept one distinct, identity-bound image. Never guess from folder order."""
    directory = backup_root(identity, root)
    candidates = [Path(explicit)] if explicit else directory.glob("*/" + STOCK)
    result = None
    for path in candidates:
        sidecar = path.with_name("identity.json")
        if (path.name != STOCK or path.is_symlink() or path.parent.is_symlink()
                or sidecar.is_symlink() or not path.is_file() or not sidecar.is_file()):
            raise Refused("Unverified backup. No automatic fallback.")
        try:
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            data = path.read_bytes()
        except (OSError, ValueError) as exc:
            raise Refused("Unreadable backup or metadata.") from exc
        if not data or meta != dict(identity.metadata(), schema=1, sha256=hashlib.sha256(data).hexdigest()):
            raise Refused("Backup identity or checksum mismatch.")
        if result is not None and data != result[0]:
            raise Refused("Conflicting backups. Select a verified file explicitly.")
        result = data, path
    if not result:
        raise Refused("No verified backup for this exact device and build.")
    return result
