#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
SDK="${ANDROID_HOME:-$HOME/Library/Android/sdk}"
BT="$SDK/build-tools/35.0.1"
PLAT="$SDK/platforms/android-35/android.jar"

mkdir -p "$DIR/build/gen" "$DIR/build/obj" "$DIR/build/dex" "$DIR/dist" "$DIR/res/mipmap-xxxhdpi"

# Generate clean 192x192 app icon (dark slate + sky-blue globe/badge)
python3 - << 'PY' "$DIR/res/mipmap-xxxhdpi/ic_launcher.png"
import math, struct, sys, zlib

out = sys.argv[1]
W = H = 192
rows = []
cx, cy = W / 2, H / 2
for y in range(H):
    row = bytearray([0])
    for x in range(W):
        # Smooth dark slate background (#0F172A -> #1E293B)
        t = y / (H - 1)
        r = int(15 + (30 - 15) * t)
        g = int(23 + (41 - 23) * t)
        b = int(42 + (59 - 42) * t)
        dx, dy = x - cx, y - cy
        d = math.hypot(dx, dy)
        # Sky-blue glowing ring (#38BDF8) + inner globe lines
        if 48 <= d <= 58:
            r, g, b = 56, 189, 248
        elif d < 48:
            # Horizontal equator + latitude lines & vertical meridian ellipse
            on_eq = abs(dy) <= 3.5 or abs(abs(dy) - 24) <= 2.5
            on_mer = abs(dx) <= 3.5 or abs((dx / 24.0) ** 2 + (dy / 48.0) ** 2 - 1.0) <= 0.14
            if on_eq or on_mer:
                r, g, b = 125, 211, 252
            else:
                r, g, b = 14, 52, 92
        row.extend([r, g, b, 255])
    rows.append(bytes(row))

def chunk(tag, data):
    return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

png = b"\x89PNG\r\n\x1a\n"
png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0))
png += chunk(b"IDAT", zlib.compress(b"".join(rows), 9))
png += chunk(b"IEND", b"")
with open(out, "wb") as f:
    f.write(png)
PY

# 1. Compile resources with aapt2
"$BT/aapt2" compile --dir "$DIR/res" -o "$DIR/build/res.zip"
"$BT/aapt2" link \
  -o "$DIR/build/unaligned.apk" \
  -I "$PLAT" \
  --manifest "$DIR/AndroidManifest.xml" \
  --java "$DIR/build/gen" \
  "$DIR/build/res.zip"

# 2. Compile Java -> class -> DEX
javac -source 11 -target 11 -classpath "$PLAT" -d "$DIR/build/obj" \
  "$DIR/src/com/example/yowebsite/MainActivity.java" \
  "$DIR/build/gen/com/example/yowebsite/R.java"

"$BT/d8" --lib "$PLAT" --min-api 26 --output "$DIR/build/dex" \
  $(find "$DIR/build/obj" -name "*.class")

# 3. Package classes.dex into APK, zipalign, and sign
cp "$DIR/build/unaligned.apk" "$DIR/build/unsigned.apk"
(cd "$DIR/build/dex" && zip -q "$DIR/build/unsigned.apk" classes.dex)
"$BT/zipalign" -f 4 "$DIR/build/unsigned.apk" "$DIR/dist/yo-website.apk"

KEYSTORE="$DIR/build/yo-website.jks"
if [ ! -f "$KEYSTORE" ]; then
  keytool -genkeypair -noprompt \
    -keystore "$KEYSTORE" \
    -storepass yowebsite123 \
    -keypass yowebsite123 \
    -alias yowebsite \
    -keyalg RSA -keysize 2048 -validity 10000 \
    -dname "CN=yo-website, O=Local, C=US"
fi

"$BT/apksigner" sign \
  --ks "$KEYSTORE" \
  --ks-pass pass:yowebsite123 \
  --key-pass pass:yowebsite123 \
  --ks-key-alias yowebsite \
  "$DIR/dist/yo-website.apk"

"$BT/apksigner" verify "$DIR/dist/yo-website.apk"
ls -lh "$DIR/dist/yo-website.apk"
