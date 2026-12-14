# Phone Website Hosting + `yo-website` Android App (Non-Root, Knox `0x0`)

Turn a locked, non-rooted Samsung Galaxy A15 5G (`SM-A156U` / `SM-A156E`) into a portable ~2W personal web server with a native Android control app (`yo-website`).

## Stack (Zero Root Required)
- **Termux + Termux:Boot (F-Droid builds):** Native ARM64 Linux userspace with auto-start on reboot.
- **Caddy (`:8080`):** Static file server + local JSON access log (`~/caddy-access.log`).
- **OpenSSH (`:8022`) + `rsync`:** One-command deploys from a Mac/PC.
- **Cloudflare Tunnel (`cloudflared` CLI):** Outbound encrypted QUIC tunnel to Cloudflare — no port forwarding, hides home IP, works on any Wi-Fi network, and uses `cloudflared tunnel login` (no Zero Trust / no billing info required).
- **Site Manager (`site_manager_server.py` on `:8090`):** Local-only control UI with left sidebar tabs:
  - **Porkbun** (save API keys locally on device in `~/.porkbun.json`)
  - **Preview** (live site preview + **Full Screen** mode)
  - **My Site** (status, restart, quick homepage editor)
  - **Go Live** (Turn On / Turn Off Cloudflare Tunnel)
  - **Health** (native Android battery % + temperature, free storage, RAM, Wi-Fi IP, uptime)
  - **Visitors** (local Caddy access log viewer)
- **`yo-website` Native Android App (`yo-website-android/`):** Lightweight ~17 KB Android APK (compiled directly with `aapt2` + `javac` + `d8` + `apksigner`, no Gradle needed) with a native `BatteryManager` JS bridge (`AndroidHealth`) for live battery & temperature telemetry.

## Quick Setup
1. **Disable Android background process killers via ADB:**
   ```bash
   adb shell '
   device_config set_sync_disabled_for_tests persistent
   device_config put activity_manager max_phantom_processes 2147483647
   settings put global settings_enable_monitor_phantom_procs false
   settings put global wifi_sleep_policy 2
   dumpsys deviceidle whitelist +com.termux
   dumpsys deviceidle whitelist +com.termux.boot
   '
   ```
2. **Install Termux & Termux:Boot** from F-Droid, then run `setup_termux_server.sh yourdomain.com` inside Termux and copy `site_manager_server.py` to `~/site-manager/server.py`.
3. **Build & install `yo-website`:**
   ```bash
   cd yo-website-android && bash build.sh
   adb install -r dist/yo-website.apk
   ```
4. **Always-on battery protection:** Enable **Settings → Battery → Battery protection → Maximum (80%)** on the phone.

> **Security note:** Never commit `~/.cloudflared/`, `~/.porkbun.json`, SSH keys, or `*.jks` signing keystores to git.
