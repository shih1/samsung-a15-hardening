#!/usr/bin/env python3
"""Download and sideload curated open-source Android essentials via ADB."""

import json
import os
import shutil
import subprocess
import tempfile
import urllib.request

HEADERS = {"User-Agent": "Mozilla/5.0"}


def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req) as resp:
        return json.load(resp)


def fdroid_latest(pkg: str):
    data = fetch_json(f"https://f-droid.org/api/v1/packages/{pkg}")
    code = data["suggestedVersionCode"]
    return f"{pkg}_{code}.apk", f"https://f-droid.org/repo/{pkg}_{code}.apk"


def gh_latest(repo: str, match_fn):
    data = fetch_json(f"https://api.github.com/repos/{repo}/releases/latest")
    for asset in data.get("assets", []):
        if match_fn(asset["name"]):
            return asset["name"], asset["browser_download_url"]
    return None, None


def signal_latest():
    data = fetch_json("https://updates.signal.org/android/latest.json")
    return "Signal.apk", data["url"]


TARGETS = [
    ("F-Droid", ("direct", "FDroid.apk", "https://f-droid.org/F-Droid.apk")),
    ("Aurora Store", ("fdroid", "com.aurora.store")),
    ("Aegis 2FA", ("fdroid", "com.beemdevelopment.aegis")),
    ("Organic Maps", ("fdroid", "app.organicmaps")),
    ("NewPipe", ("gh", "TeamNewPipe/NewPipe", lambda n: n.endswith(".apk"))),
    ("Cromite Browser", ("gh", "uazo/cromite", lambda n: n == "arm64_ChromePublic.apk")),
    ("Signal", ("signal",)),
    ("HeliBoard Keyboard", ("gh", "Helium314/HeliBoard", lambda n: n.endswith(".apk") and "release" in n.lower())),
    ("KeePassDX", ("fdroid", "com.kunzisoft.keepass.libre")),
    ("Proton VPN", ("fdroid", "ch.protonvpn.android")),
    ("Thunderbird Email", ("fdroid", "net.thunderbird.android")),
]


def main():
    tmpdir = tempfile.mkdtemp(prefix="foss_apks_")
    try:
        for label, spec in TARGETS:
            try:
                if spec[0] == "direct":
                    fname, url = spec[1], spec[2]
                elif spec[0] == "fdroid":
                    fname, url = fdroid_latest(spec[1])
                elif spec[0] == "gh":
                    fname, url = gh_latest(spec[1], spec[2])
                elif spec[0] == "signal":
                    fname, url = signal_latest()
                else:
                    continue

                if not url:
                    print(f"[SKIP] {label}: could not resolve download URL", flush=True)
                    continue

                out = os.path.join(tmpdir, fname)
                print(f"Downloading {label} ({fname})...", flush=True)
                subprocess.run(["curl", "-fL", "-s", url, "-o", out], check=True)
                print(f"Installing {label}...", flush=True)
                res = subprocess.run(["adb", "install", "-r", out], capture_output=True, text=True)
                print(f"  {label} -> {res.stdout.strip() or res.stderr.strip()}", flush=True)
            except Exception as exc:
                print(f"  {label} FAILED: {exc}", flush=True)

        print("\nSetting Cromite as default browser and HeliBoard as default keyboard...")
        subprocess.run(
            ["adb", "shell", "cmd role add-role-holder android.app.role.BROWSER org.cromite.cromite"],
            check=False,
        )
        subprocess.run(["adb", "shell", "ime enable helium314.keyboard/.latin.LatinIME"], check=False)
        subprocess.run(["adb", "shell", "ime set helium314.keyboard/.latin.LatinIME"], check=False)
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    main()
