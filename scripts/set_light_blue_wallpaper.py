#!/usr/bin/env python3
"""Generate a clean 1080x2340 soft light-blue gradient wallpaper and push to phone."""

import os
import struct
import subprocess
import tempfile
import zlib

W, H = 1080, 2340
R1, G1, B1 = 216, 238, 255  # #D8EEFF
R2, G2, B2 = 169, 212, 250  # #A9D4FA


def make_chunk(tag: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + tag
        + data
        + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
    )


def main():
    rows = []
    for y in range(H):
        t = y / (H - 1)
        r = int(R1 + (R2 - R1) * t)
        g = int(G1 + (G2 - G1) * t)
        b = int(B1 + (B2 - B1) * t)
        rows.append(b"\x00" + bytes([r, g, b]) * W)

    png = (
        b"\x89PNG\r\n\x1a\n"
        + make_chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
        + make_chunk(b"IDAT", zlib.compress(b"".join(rows), 6))
        + make_chunk(b"IEND", b"")
    )

    tmp = os.path.join(tempfile.gettempdir(), "light_blue_wallpaper.png")
    with open(tmp, "wb") as f:
        f.write(png)

    subprocess.run(["adb", "push", tmp, "/sdcard/Pictures/light_blue_wallpaper.png"], check=True)
    os.remove(tmp)

    subprocess.run(
        [
            "adb",
            "shell",
            "am broadcast -a android.intent.action.MEDIA_SCANNER_SCAN_FILE "
            "-d file:///sdcard/Pictures/light_blue_wallpaper.png >/dev/null 2>&1 || true; "
            "am start -n com.samsung.android.app.dressroom/.presentation.settings.WallpaperSettingActivity",
        ],
        check=False,
    )
    print("Pushed /sdcard/Pictures/light_blue_wallpaper.png and opened Wallpaper and style.")


if __name__ == "__main__":
    main()
