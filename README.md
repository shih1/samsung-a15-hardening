# Samsung Galaxy A15 5G (`SM-A156E`) — Clean Official Reflash & Privacy Hardening Guide (macOS Apple Silicon)

A repeatable, zero-bloatware workflow to cleanly rewrite every partition, debloat telemetry/adware, harden privacy settings, and install curated open-source apps on a **Samsung Galaxy A15 5G** from an **Apple Silicon Mac** — **without unlocking the bootloader or blowing the Samsung Knox eFuse (`0x0`)**, keeping **Verified Boot `green`** and hardware-backed File-Based Encryption intact.

## Why Official Stock Reflash Instead of a Custom ROM on Samsung A15?
- **No official GrapheneOS / LineageOS builds** exist for `SM-A156E` (MediaTek).
- Unlike Google Pixels, **Samsung does not allow re-locking the bootloader** on non-Samsung OS images — flashing an unofficial GSI leaves Verified Boot permanently disabled, blows the Knox eFuse (`0x1`, irreversible), and breaks Play Integrity / banking / Wallet apps.
- Flashing **official Samsung-signed 4-file firmware (`BL` + `AP` + `CP` + `CSC`)** rewrites bootloader, modem/radio, kernel, OS, vendor, and userdata from scratch while keeping **Knox `0x0`**, **Verified Boot `green`**, and official monthly security patches.

## Critical Gotchas (macOS Apple Silicon + Android 17)
1. **Use `samloader-rs` v2.1.0** (`topjohnwu/samloader-rs`), **not** v2.2.0 and **not** Heimdall/OdinMac:
   - Legacy Heimdall v1.4.2 fails protocol handshake on `SM-A156E` (Odin v4 protocol).
   - `samloader-rs` v2.2.0 has a false-positive `Dynamic partition pre-flight check failed` bug on Android 17 `super.img`.
   - `samloader-rs` **v2.1.0** downloads directly from Samsung FUS and flashes all 4 files cleanly in ~4 minutes.
2. **macOS USB permission prompt:** When the phone enters Download Mode (`0x04e8:0x685d`), macOS holds the device `!registered` until you click **Allow** on **"Allow accessory to connect?"**.
3. **One handshake per Download Mode boot:** Samsung Download Mode only accepts one handshake session per boot. Do not run `samloader detect` immediately before `samloader flash` in the same session.
4. **Android 17 system app removal:** Android 17 restricts `pm uninstall --user 0` on protected system apps; use `pm disable-user --user 0` for system packages.
5. **Disable `com.samsung.android.app.omcagent` BEFORE connecting to Wi-Fi:** Otherwise Samsung queues ~100 MB of silent sponsored/regional app installs as soon as Wi-Fi connects.

---

## Quick Start

### 1. Optional Free-Space Encrypted Overwrite
With USB debugging enabled on the phone:
```bash
bash scripts/overwrite_free_space.sh
```
Writes encrypted AES-256-XTS ciphertext across ~99% of free internal storage (leaving ~1.5 GB headroom) and removes the temp files.

### 2. Download & Flash Official 4-File Stock Firmware
Check your phone's exact model & CSC:
```bash
adb shell 'getprop ro.product.model; getprop ro.csc.sales_code'
```
Download `samloader-rs` v2.1.0 (`samloader-v2.1.0-macos-universal.zip`) from [`topjohnwu/samloader-rs`](https://github.com/topjohnwu/samloader-rs/releases/tag/2.1.0):
```bash
mkdir -p /tmp/samloader && cd /tmp/samloader
curl -fL "https://github.com/topjohnwu/samloader-rs/releases/download/2.1.0/samloader-v2.1.0-macos-universal.zip" -o samloader.zip
unzip -o samloader.zip && chmod +x samloader

mkdir -p fw fw_extracted
./samloader download -m SM-A156E -r THL -j 8 -d fw
unzip -o fw/*.zip -d fw_extracted
./samloader verify-md5 fw_extracted/*.tar.md5
```
Boot into **Samsung Download Mode** (`adb reboot download`, or from powered off: unplug USB → hold **Vol Up + Vol Down** → plug USB in → press **Vol Up** once), click **Allow** on macOS if prompted, and flash (use **`CSC_`**, **not** `HOME_CSC_`):
```bash
./samloader flash --skip-md5 \
  --BL fw_extracted/BL_*.tar.md5 \
  --AP fw_extracted/AP_*.tar.md5 \
  --CP fw_extracted/CP_*.tar.md5 \
  --CSC fw_extracted/CSC_*.tar.md5
```

### 3. Offline First-Boot Setup
1. **Do NOT connect to Wi-Fi yet.**
2. Skip Google & Samsung account sign-in, uncheck telemetry/diagnostics, and set a strong lock screen password/PIN.
3. Enable USB debugging: **Settings → About phone → Software information → tap `Build number` 7× → Developer options → `USB debugging` ON → Allow**.

### 4. Debloat & Harden (While Offline)
```bash
bash scripts/debloat_and_harden.sh
```
- Removes/disables AppCloud/ironSource, `omcagent`, Facebook + Meta background stubs, LinkedIn/Netflix/Spotify/Office/OneDrive preloads, Samsung telemetry/Cloud/Pass/Pay/Galaxy Store/Dynamic Lock, and Google bloat.
- Sets encrypted Private DNS (`dns.quad9.net`), disables Wi-Fi/BT background scanning, hides lock-screen notification contents, enables Lockdown mode, enables Wi-Fi Calling, speeds up UI animations (`0.5×`), and disables Circle to Search.

### 5. Sideload Curated Open-Source Essentials
```bash
python3 scripts/install_foss_apps.py
```
Installs directly from `f-droid.org`, `signal.org`, and official GitHub releases:
- **F-Droid** (open-source app store)
- **Aurora Store** (anonymous Play Store client, no Google account needed)
- **Cromite** (hardened Chromium browser with ad/tracker blocking — set as default browser)
- **Signal** (end-to-end encrypted messaging & Wi-Fi calls)
- **HeliBoard** (100% offline open-source keyboard — enabled & set as default IME)
- **Aegis** (encrypted open-source 2FA)
- **KeePassDX** (offline encrypted password vault)
- **Organic Maps** (offline OpenStreetMap navigation)
- **NewPipe** (ad-free, tracker-free YouTube)
- **Proton VPN** (open-source VPN)
- **Thunderbird** (open-source email client)

### 6. Minimal Light-Blue Wallpaper
```bash
python3 scripts/set_light_blue_wallpaper.py
```
Generates a native `1080×2340` sky-blue gradient wallpaper, pushes it to `/sdcard/Pictures/`, triggers MediaScanner, and opens Samsung **Wallpaper and style**.

### 7. Final Lock-Down
1. Clean up `/tmp/samloader` (~15 GB).
2. Remove any leftover grey placeholder stub icons (e.g. Lazada) from the App Drawer via long-press → **Remove**.
3. **Settings → Developer options → toggle OFF** and unplug USB.
4. **Settings → Security and privacy → Auto Blocker → ON** *(toggle off briefly whenever installing/updating APKs from F-Droid or Aurora Store)*.
