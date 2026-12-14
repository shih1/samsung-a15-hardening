# Agent Handoff — Samsung Galaxy A15 5G Clean Rewrite & Hardening

## Current Status
- **Phone #1 (Galaxy A15 5G):** Complete (backed up, 220.5 GB overwritten, official Android 17 flashed via `samloader-rs` v2.1.0 with Knox `0` + Verified Boot `green`, debloated, hardened, 11 FOSS apps installed, Wi-Fi Calling enabled, light-blue wallpaper applied, Home screen cleaned).
- **Phone #2 (Galaxy A15 5G):** Currently **dead battery — plugged in and charging**. Once it powers on and charges enough to boot (aim for ≥40% battery before flashing firmware!), run the exact same pipeline below.

## Execution Checklist for Phone #2
1. **Check battery & backup needs first:**
   - Once Phone #2 boots, ask the user if anything needs to be backed up before wiping (photos, 2FA, Clipper/Wallet, chats, SIM).
   - Check model & CSC: `adb shell 'getprop ro.product.model; getprop ro.csc.sales_code; getprop ro.boot.verifiedbootstate; getprop ro.boot.warranty_bit'`
2. **Free-space overwrite:**
   - Run `bash scripts/overwrite_free_space.sh` (skip if battery <50% or user wants to go straight to flash).
3. **Official 4-file stock firmware flash (`samloader-rs` v2.1.0):**
   - Download `samloader-rs` **v2.1.0** (NOT v2.2.0, NOT OdinMac/Heimdall).
   - Download latest official firmware for Phone #2's exact model & CSC (`./samloader download -m <MODEL> -r <CSC> -j 8 -d fw`), unzip, verify MD5.
   - Reboot into Download Mode (`adb reboot download` or Vol Up + Vol Down while plugging USB in → Vol Up once).
   - Verify macOS allowed the USB accessory (`ioreg -p IOUSB -l -w 0 | grep -i -A 6 "SAMSUNG USB@"` shows `registered, matched`).
   - Do **not** run `samloader detect` before `samloader flash` (only 1 handshake per Download Mode boot).
   - Flash with `CSC_*` (NOT `HOME_CSC_*`): `./samloader flash --skip-md5 --BL ... --AP ... --CP ... --CSC ...`
4. **Offline first-boot setup:**
   - Keep **Wi-Fi OFF** during setup, skip Google & Samsung accounts, uncheck diagnostics/marketing, set strong lock password/PIN.
   - Enable Developer options (**Settings → About phone → Software information → tap `Build number` 7×**) → enable **USB debugging** → tap **Allow**.
5. **Debloat + harden (before Wi-Fi):**
   - Verify `ro.boot.verifiedbootstate == green`, `ro.boot.warranty_bit == 0`, `ro.crypto.state == encrypted`.
   - Run `bash scripts/debloat_and_harden.sh` (note: kills `com.samsung.android.app.omcagent` so no 100 MB silent install triggers on Wi-Fi, enables Wi-Fi Calling, sets `dns.quad9.net`, disables Circle to Search, sets `0.5×` animations & never-sleep screen timeout if desired).
6. **Sideload 11 open-source apps:**
   - Run `python3 scripts/install_foss_apps.py` (F-Droid, Aurora Store, Cromite, Signal, HeliBoard, Aegis, KeePassDX, Organic Maps, NewPipe, Proton VPN, Thunderbird + sets Cromite default browser & HeliBoard default keyboard).
7. **Wallpaper & Home screen cleanup:**
   - Run `python3 scripts/set_light_blue_wallpaper.py` and apply to Lock + Home screen.
   - Remove empty Weather widget, Clock on Page 2, and any grey placeholder stub icons (like Lazada) from the App Drawer; put core FOSS apps cleanly on Home.
8. **Cleanup & lock-down:**
   - Delete temporary firmware files on Mac (`/tmp/samloader`).
   - Remind user to toggle **Developer options OFF**, unplug USB, and turn **Auto Blocker ON**.
