"""Signal checks calibrated on the pinned fixtures. No flight/latency claim."""
import math

# Good and weak lanes have different expectations. Overload and the dead lane
# are negative controls, never proof of a signal even if noise fills the raster.
MINIMUMS = {
    ("s8_1.iq", 0): (130, 100),
    ("s8_6.iq", 0): (130, 80),
    ("t_a0c.iq", 1): (120, 70),
    ("b5_0c.iq", 1): (60, 12),
}
CONTROLS = {("s4_3.iq", 0), ("b5_0c.iq", 0)}
EXPECTED = set(MINIMUMS) | CONTROLS | {("t_a0c.iq", 0)}
FLOORS = {
    "NTSC": dict(original=21, awgn20=20, awgn10=18, mute1=19, mute4=19, mute6=19),
    "PAL": dict(original=17, awgn20=14, awgn10=13, mute1=16, mute4=16, mute6=16),
}


def require_inventory(fixtures):
    lanes = [(f["file"], i) for f in fixtures for i in range(f["lanes"])]
    if len(lanes) != len(EXPECTED) or set(lanes) != EXPECTED:
        raise ValueError("Missing, duplicate or uncalibrated recording")
    if any(f["standard"] != "NTSC" or f["continuous"] is not False for f in fixtures):
        raise ValueError("Expected independent NTSC snapshots")


def measure_rows(image):
    """Independently check the exported pixels, including in the quick replay."""
    w, h, channels, raw = image
    if w != 640 or h not in (240, 288) or channels != 3:
        raise ValueError("Unexpected RGB raster")
    count = 0
    for y in range(h):
        start = (y*w + 20)*3
        row = raw[start:start+600*3]
        values = [(77*r + 150*g + 29*b) >> 8 for r,g,b in zip(row[::3], row[1::3], row[2::3])]
        count += max(values) - min(values) >= 24
    return count


def check_real(name, lane, metrics):
    key = name, lane
    if key in CONTROLS:
        return "negative_control"
    if key not in MINIMUMS:
        return "diagnostic"
    sync, rows = MINIMUMS[key]
    if metrics["hsync"] < sync or metrics["contrast_rows"] < rows or metrics["vsync"] < 1:
        raise ValueError(f"{name} lane {lane}: insufficient sync or visible picture")
    return "passed"


def check_synthetic(standard, case, metrics):
    psnr = metrics["luma_psnr_db"]
    floor = FLOORS[standard][case]
    chroma = metrics["chroma_proxy_mae_8bit"]
    expected_mute = int(case[4:])*15360 if case.startswith("mute") else 0
    if (not math.isfinite(psnr) or psnr < floor or not math.isfinite(chroma)
            or chroma > (40 if standard == "NTSC" else 70)
            or metrics["contrast_rows"] < 180 or metrics["fields"] < 1
            or metrics["color_locked"] != 1 or metrics["muted_samples"] != expected_mute):
        raise ValueError(f"{standard}/{case}: picture regression (PSNR {psnr}, minimum {floor} dB)")
