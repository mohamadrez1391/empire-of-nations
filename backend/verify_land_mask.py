"""Print an ASCII view of the land mask to sanity-check the rasteriser.

Usage:  python verify_land_mask.py
"""
import os
import struct

HERE = os.path.dirname(os.path.abspath(__file__))
MASK = os.path.join(HERE, "land_mask.bin")
RES = 0.25


def load():
    with open(MASK, "rb") as fh:
        width, height, _ = struct.unpack("<III", fh.read(12))
        data = fh.read()
    return width, height, data


def main():
    width, height, data = load()
    print(f"mask {width}x{height} at {RES} deg\n")

    # Sample known points: (label, lat, lon, expected)
    probes = [
        ("Sahara (Libya)", 27.0, 17.0, "land"),
        ("Amazon (Brazil)", -3.0, -60.0, "land"),
        ("Siberia (Russia)", 65.0, 100.0, "land"),
        ("Himalaya (Nepal)", 28.0, 84.0, "land"),
        ("Mid-Atlantic", 30.0, -40.0, "ocean"),
        ("Mid-Pacific", 0.0, -150.0, "ocean"),
        ("Indian Ocean", -20.0, 80.0, "ocean"),
        ("North Sea", 56.0, 3.0, "ocean"),
        ("Antarctica", -80.0, 0.0, "land"),
    ]
    ok = bad = 0
    for label, lat, lon, expected in probes:
        col = int((lon + 180.0) / RES)
        row = int((lat + 90.0) / RES)
        if 0 <= row < height and 0 <= col < width:
            got = "land" if data[row * width + col] else "ocean"
        else:
            got = "out-of-range"
        good = got == expected
        ok += good
        bad += not good
        print(f"  [{'OK ' if good else 'BAD'}] {label:<20} expected={expected:<6} got={got}")
    print(f"\n{ok} correct, {bad} wrong")

    # Coarse world outline, 4:1 aspect to fit a terminal.
    print("\n--- world outline (# = land) ---")
    step = 4
    for row in range(height - 1, -1, -step * 2):
        line = []
        for col in range(0, width, step):
            line.append("#" if data[row * width + col] else ".")
        print("".join(line))


if __name__ == "__main__":
    main()
