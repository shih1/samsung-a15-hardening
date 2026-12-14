#!/data/data/com.termux/files/usr/bin/python3
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import subprocess
import time
import urllib.error
import urllib.request

HOME = os.path.expanduser("~")
WWW = os.path.join(HOME, "www", "example.com")
TOKEN_FILE = os.path.join(HOME, ".cloudflared", "token")
PORKBUN_FILE = os.path.join(HOME, ".porkbun.json")
MENUS_FILE = os.path.join(HOME, "site-manager", "menus.json")
NAMED_LOG = os.path.join(HOME, "cloudflared.log")
ACCESS_LOG = os.path.join(HOME, "caddy-access.log")
CADDYFILE = os.path.join(HOME, "Caddyfile")


def run(cmd):
    return subprocess.run(cmd, shell=True, capture_output=True, text=True).stdout.strip()


def get_lan_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("1.1.1.1", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


def load_json(path, default):
    try:
        with open(path) as f:
            return json.load(f)
    except Exception:
        return default


def save_json(path, data, mode=0o600):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(data, f, indent=2)
    os.chmod(path, mode)


def porkbun_api(endpoint, payload):
    url = f"https://api.porkbun.com/api/json/v3/{endpoint}"
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "User-Agent": "yo-website/1.0"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        raw = e.read().decode(errors="ignore")
        try:
            return json.loads(raw)
        except Exception:
            return {"status": "ERROR", "message": f"HTTP {e.code}: {raw[:160]}"}
    except Exception as e:
        return {"status": "ERROR", "message": str(e)}


def get_health():
    du = shutil.disk_usage(HOME)
    mem_total = mem_avail = 0
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemTotal:"):
                mem_total = int(line.split()[1])
            elif line.startswith("MemAvailable:"):
                mem_avail = int(line.split()[1])
    except Exception:
        pass
    mem_used_mb = round((mem_total - mem_avail) / 1024) if mem_total else 0
    mem_total_mb = round(mem_total / 1024) if mem_total else 0
    return {
        "site_on": bool(run('pgrep -f "caddy"')),
        "tunnel_on": bool(run('pgrep -f "cloudflared"')),
        "lan_ip": get_lan_ip(),
        "uptime": run("uptime -p 2>/dev/null || uptime"),
        "disk_free_gb": round(du.free / (1024**3), 1),
        "disk_total_gb": round(du.total / (1024**3), 1),
        "ram_used_mb": mem_used_mb,
        "ram_total_mb": mem_total_mb,
    }


def get_visitors(limit=40):
    hits = []
    total = 0
    if not os.path.exists(ACCESS_LOG):
        return {"total": 0, "hits": []}
    try:
        with open(ACCESS_LOG, errors="ignore") as f:
            lines = f.readlines()
        for line in lines:
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except Exception:
                continue
            req = ev.get("request", {})
            headers = req.get("headers", {})
            ip = (headers.get("Cf-Connecting-Ip") or [""])[0] or req.get("remote_ip", "")
            path = req.get("uri", "/")
            status = ev.get("status", 200)
            ts = ev.get("ts", 0)
            tstr = time.strftime("%b %d %H:%M:%S", time.localtime(ts)) if ts else ""
            total += 1
            hits.append({"time": tstr, "path": path, "status": status, "ip": ip})
    except Exception:
        pass
    hits.reverse()
    return {"total": total, "hits": hits[:limit]}


def get_status():
    pb = load_json(PORKBUN_FILE, {})
    return {
        "site_on": bool(run('pgrep -f "caddy"')),
        "tunnel_on": bool(run('pgrep -f "cloudflared"')),
        "has_token": os.path.exists(TOKEN_FILE) and bool(open(TOKEN_FILE).read().strip()),
        "lan_ip": get_lan_ip(),
        "porkbun_saved": bool(pb.get("apikey") and pb.get("secretapikey")),
        "porkbun_domain": pb.get("domain", "example.com"),
        "menus": load_json(MENUS_FILE, []),
    }


HTML = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>yo-website</title>
<style>
  :root { color-scheme: dark; }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: -apple-system, system-ui, sans-serif;
    background: #0f172a; color: #f8fafc; display: flex; min-height: 100vh;
  }
  /* Left Side Tab Rail */
  nav {
    width: 92px; flex-shrink: 0; background: #1e293b; border-right: 1px solid #334155;
    display: flex; flex-direction: column; padding: 10px 6px; gap: 8px;
  }
  .tab {
    background: transparent; color: #94a3b8; border: 1px solid transparent;
    border-radius: 12px; padding: 12px 4px; font-size: 0.78rem; font-weight: 700;
    text-align: center; cursor: pointer; word-break: break-word; line-height: 1.2;
  }
  .tab.active { background: #38bdf8; color: #0f172a; }
  .tab.add { margin-top: auto; border: 1px dashed #475569; color: #cbd5e1; }
  /* Main Content */
  main { flex: 1; padding: 14px; overflow-y: auto; max-width: 100%; }
  .panel { display: none; }
  .panel.active { display: block; }
  h2 { margin: 0 0 6px; font-size: 1.2rem; }
  p.sub { margin: 0 0 14px; color: #94a3b8; font-size: 0.85rem; }
  .card {
    background: #1e293b; border: 1px solid #334155; border-radius: 14px;
    padding: 14px; margin-bottom: 12px;
  }
  label { display: block; font-size: 0.8rem; font-weight: 700; color: #cbd5e1; margin: 10px 0 4px; }
  label:first-child { margin-top: 0; }
  input, textarea {
    width: 100%; background: #0f172a; color: #f8fafc; border: 1px solid #475569;
    border-radius: 10px; padding: 11px; font-size: 0.9rem; font-family: inherit;
  }
  textarea { min-height: 150px; font-family: ui-monospace, monospace; font-size: 0.82rem; }
  .btn {
    width: 100%; margin-top: 10px; background: #38bdf8; color: #0f172a;
    border: 0; border-radius: 12px; padding: 13px; font-size: 0.95rem;
    font-weight: 800; cursor: pointer;
  }
  .btn.sec { background: #334155; color: #f8fafc; }
  .btn.red { background: #ef4444; color: #fff; }
  .dot {
    display: inline-block; width: 10px; height: 10px; border-radius: 50%;
    margin-right: 6px; background: #ef4444;
  }
  .dot.on { background: #22c55e; }
  .msg {
    margin-top: 10px; font-size: 0.85rem; color: #6ee7b7;
    white-space: pre-wrap; word-break: break-word;
  }
  .msg.err { color: #fca5a5; }
  a { color: #7dd3fc; }
  body.fullscreen nav { display: none; }
  body.fullscreen main { padding: 0; }
  body.fullscreen #preview-bar { display: none; }
  body.fullscreen #preview-frame {
    height: 100vh !important; border: 0 !important; border-radius: 0 !important;
  }
  #exit-fs {
    display: none; position: fixed; top: 10px; right: 10px; z-index: 99;
    background: rgba(15, 23, 42, 0.85); color: #f8fafc; border: 1px solid #475569;
    border-radius: 999px; padding: 7px 14px; font-size: 0.8rem; font-weight: 700; cursor: pointer;
  }
  body.fullscreen #exit-fs { display: block; }
</style>
</head>
<body>
<button id="exit-fs" onclick="toggleFullScreen(false)">Exit Full Screen</button>

<nav id="sidebar">
  <button class="tab active" data-tab="porkbun" onclick="openTab('porkbun')">Porkbun</button>
  <button class="tab" data-tab="preview" onclick="openTab('preview')">Preview</button>
  <button class="tab" data-tab="site" onclick="openTab('site')">My Site</button>
  <button class="tab" data-tab="golive" onclick="openTab('golive')">Go Live</button>
  <button class="tab" data-tab="health" onclick="openTab('health')">Health</button>
  <button class="tab" data-tab="visitors" onclick="openTab('visitors')">Visitors</button>
</nav>

<main>
  <!-- 1. PORKBUN (DEFAULT FIRST MENU) -->
  <section id="panel-porkbun" class="panel active">
    <h2>Porkbun</h2>
    <p class="sub">Paste your Porkbun keys once. Done.</p>

    <div class="card">
      <label>Domain</label>
      <input id="pb-domain" value="example.com" placeholder="example.com">

      <label>API Key (starts with pk1_)</label>
      <input id="pb-key" type="password" placeholder="Paste API Key here">

      <label>Secret Key (starts with sk1_)</label>
      <input id="pb-secret" type="password" placeholder="Paste Secret Key here">

      <button class="btn" onclick="savePorkbun()">Save &amp; Test</button>
      <div id="pb-msg" class="msg"></div>
    </div>
  </section>

  <!-- 1b. LIVE PREVIEW -->
  <section id="panel-preview" class="panel">
    <div id="preview-bar" style="display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:10px">
      <h2 style="margin:0">Preview</h2>
      <button class="btn" style="width:auto;margin:0;padding:8px 12px;font-size:0.8rem" onclick="toggleFullScreen(true)">Full Screen</button>
    </div>
    <iframe id="preview-frame" src="http://127.0.0.1:8080" style="width:100%;height:calc(100vh - 88px);border:1px solid #334155;border-radius:14px;background:#0e0e0e"></iframe>
  </section>

  <!-- 2. MY SITE -->
  <section id="panel-site" class="panel">
    <h2>My Site</h2>
    <p class="sub">Your phone is the server.</p>

    <div class="card">
      <div style="font-size:1rem;font-weight:700;margin-bottom:8px">
        <span id="site-dot" class="dot"></span>
        <span id="site-label">Checking...</span>
      </div>
      <div id="site-link" style="font-size:0.88rem;margin-bottom:6px"></div>
      <button class="btn" onclick="restartSite()">Restart Site</button>
      <div id="site-msg" class="msg"></div>
    </div>

    <div class="card">
      <label>Edit Homepage (index.html)</label>
      <textarea id="site-html" spellcheck="false"></textarea>
      <button class="btn" onclick="saveSite()">Save Homepage</button>
      <div id="edit-msg" class="msg"></div>
    </div>
  </section>

  <!-- 3. GO LIVE (TUNNEL) -->
  <section id="panel-golive" class="panel">
    <h2>Go Live</h2>
    <p class="sub">Cloudflare Tunnel for example.com (no billing needed).</p>

    <div class="card">
      <div style="font-size:1rem;font-weight:700;margin-bottom:10px">
        <span id="tun-dot" class="dot"></span>
        <span id="tun-label">Checking...</span>
      </div>
      <p class="sub" style="margin-bottom:10px">Tunnel: <code>yo-website</code> &rarr; <code>example.com</code></p>
      <button class="btn" onclick="startTunnel()">Turn On</button>
      <button class="btn red" onclick="stopTunnel()">Turn Off</button>
      <div id="tun-msg" class="msg"></div>
    </div>
  </section>

  <!-- 3b. HEALTH -->
  <section id="panel-health" class="panel">
    <h2>Phone Health</h2>
    <p class="sub">Live pocket server vitals.</p>

    <div class="card" style="display:grid;grid-template-columns:1fr 1fr;gap:10px">
      <div style="background:#0f172a;padding:12px;border-radius:10px">
        <div style="color:#94a3b8;font-size:0.75rem;font-weight:700">BATTERY</div>
        <div id="h-bat" style="font-size:1.35rem;font-weight:800;margin-top:4px">--</div>
      </div>
      <div style="background:#0f172a;padding:12px;border-radius:10px">
        <div style="color:#94a3b8;font-size:0.75rem;font-weight:700">TEMP</div>
        <div id="h-temp" style="font-size:1.35rem;font-weight:800;margin-top:4px">--</div>
      </div>
      <div style="background:#0f172a;padding:12px;border-radius:10px">
        <div style="color:#94a3b8;font-size:0.75rem;font-weight:700">FREE STORAGE</div>
        <div id="h-disk" style="font-size:1.2rem;font-weight:800;margin-top:4px">--</div>
      </div>
      <div style="background:#0f172a;padding:12px;border-radius:10px">
        <div style="color:#94a3b8;font-size:0.75rem;font-weight:700">RAM USED</div>
        <div id="h-ram" style="font-size:1.2rem;font-weight:800;margin-top:4px">--</div>
      </div>
    </div>

    <div class="card">
      <div id="h-extra" style="font-size:0.88rem;line-height:1.7;color:#cbd5e1">Loading...</div>
      <button class="btn sec" onclick="loadHealth()">Refresh Vitals</button>
    </div>
  </section>

  <!-- 3c. VISITORS -->
  <section id="panel-visitors" class="panel">
    <h2>Visitors</h2>
    <p class="sub">Live hits to your phone server (100% local log).</p>

    <div class="card">
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:10px">
        <strong id="v-total">0 hits</strong>
        <button class="btn sec" style="width:auto;margin:0;padding:8px 12px;font-size:0.8rem" onclick="loadVisitors()">Refresh</button>
      </div>
      <div id="v-list" style="font-family:ui-monospace,monospace;font-size:0.78rem;line-height:1.6;color:#cbd5e1;max-height:52vh;overflow-y:auto">No visits yet.</div>
      <button class="btn red" onclick="clearVisitors()">Clear Log</button>
    </div>
  </section>

  <!-- 4. ADD NEW MENU -->
  <section id="panel-addmenu" class="panel">
    <h2>Add Menu</h2>
    <p class="sub">Add a new tab to the left bar.</p>

    <div class="card">
      <label>Menu Name</label>
      <input id="new-name" placeholder="e.g. Notes, Links, API">
      <label>Content / Note / URL</label>
      <textarea id="new-body" placeholder="Write anything or paste a link..."></textarea>
      <button class="btn" onclick="addMenu()">Add to Left Bar</button>
      <div id="add-msg" class="msg"></div>
    </div>
  </section>

  <!-- CUSTOM MENU VIEWER -->
  <section id="panel-custom" class="panel">
    <h2 id="cust-title">Menu</h2>
    <div class="card">
      <textarea id="cust-body"></textarea>
      <button class="btn" onclick="saveCustomMenu()">Save</button>
      <button class="btn red" onclick="deleteCustomMenu()">Delete Menu</button>
      <div id="cust-msg" class="msg"></div>
    </div>
  </section>
</main>

<script>
let state = { menus: [] };
let activeCustomId = null;

function openTab(id) {
  document.querySelectorAll(".tab").forEach(b => b.classList.toggle("active", b.dataset.tab === id));
  document.querySelectorAll(".panel").forEach(p => p.classList.remove("active"));
  if (id.startsWith("custom:")) {
    activeCustomId = id.slice(7);
    const m = (state.menus || []).find(x => x.id === activeCustomId);
    if (m) {
      document.getElementById("cust-title").textContent = m.name;
      document.getElementById("cust-body").value = m.body || "";
      document.getElementById("cust-msg").textContent = "";
    }
    document.getElementById("panel-custom").classList.add("active");
  } else {
    activeCustomId = null;
    document.getElementById("panel-" + id).classList.add("active");
    if (id === "preview") reloadPreview();
    if (id === "health") loadHealth();
    if (id === "visitors") loadVisitors();
  }
}

function reloadPreview() {
  const f = document.getElementById("preview-frame");
  if (f) f.src = "http://" + location.hostname + ":8080/?t=" + Date.now();
}

function toggleFullScreen(on) {
  document.body.classList.toggle("fullscreen", !!on);
}

async function loadHealth() {
  const h = await (await fetch("/api/health")).json();
  let bat = "--", temp = "--";
  try {
    if (window.AndroidHealth && window.AndroidHealth.getBatteryJson) {
      const b = JSON.parse(window.AndroidHealth.getBatteryJson());
      if (b.pct >= 0) bat = b.pct + "%" + (b.charging ? " ⚡" : "");
      if (b.temp_f) temp = b.temp_f.toFixed(0) + "°F";
    }
  } catch (e) {}
  document.getElementById("h-bat").textContent = bat;
  document.getElementById("h-temp").textContent = temp;
  document.getElementById("h-disk").textContent = h.disk_free_gb + " GB";
  document.getElementById("h-ram").textContent = (h.ram_used_mb / 1024).toFixed(1) + " / " + (h.ram_total_mb / 1024).toFixed(1) + " GB";
  document.getElementById("h-extra").innerHTML =
    "Site: <strong>" + (h.site_on ? "ON" : "OFF") + "</strong> &nbsp;|&nbsp; Tunnel: <strong>" + (h.tunnel_on ? "ON" : "OFF") + "</strong><br>" +
    "Wi-Fi IP: <code>" + h.lan_ip + "</code><br>" +
    "Uptime: " + h.uptime;
}

async function loadVisitors() {
  const v = await (await fetch("/api/visitors")).json();
  document.getElementById("v-total").textContent = v.total + " total hit" + (v.total === 1 ? "" : "s");
  const el = document.getElementById("v-list");
  if (!v.hits || !v.hits.length) {
    el.textContent = "No visits yet. Open http://" + (state.lan_ip || "192.168.1.100") + ":8080 to test!";
    return;
  }
  el.innerHTML = v.hits.map(x =>
    "<div style='padding:6px 0;border-bottom:1px solid #334155'>" +
    "<span style='color:#38bdf8'>" + x.path + "</span> " +
    "<span style='color:#6ee7b7'>" + x.status + "</span><br>" +
    "<span style='color:#94a3b8'>" + x.time + " · " + x.ip + "</span></div>"
  ).join("");
}

async function clearVisitors() {
  await fetch("/api/visitors", { method: "DELETE" });
  loadVisitors();
}

function renderCustomTabs() {
  const wrap = document.getElementById("customTabs");
  if (!wrap) return;
  wrap.innerHTML = "";
  (state.menus || []).forEach(m => {
    const b = document.createElement("button");
    b.className = "tab";
    b.dataset.tab = "custom:" + m.id;
    b.textContent = m.name;
    b.onclick = () => openTab("custom:" + m.id);
    wrap.appendChild(b);
  });
}

async function refresh() {
  state = await (await fetch("/api/status")).json();
  document.getElementById("pb-domain").value = state.porkbun_domain || "example.com";
  if (state.porkbun_saved && !document.getElementById("pb-msg").textContent) {
    document.getElementById("pb-msg").textContent = "Keys saved on phone.";
  }
  const sd = document.getElementById("site-dot");
  sd.className = "dot" + (state.site_on ? " on" : "");
  document.getElementById("site-label").textContent = state.site_on ? "Site is ON" : "Site is OFF";
  document.getElementById("site-link").innerHTML = "Local: <a href='http://" + state.lan_ip + ":8080' target='_blank'>http://" + state.lan_ip + ":8080</a>";

  const td = document.getElementById("tun-dot");
  td.className = "dot" + (state.tunnel_on ? " on" : "");
  document.getElementById("tun-label").textContent = state.tunnel_on ? "Online (Tunnel ON)" : "Offline (Tunnel OFF)";
  renderCustomTabs();
}

async function savePorkbun() {
  const msg = document.getElementById("pb-msg");
  msg.className = "msg"; msg.textContent = "Testing...";
  const r = await (await fetch("/api/porkbun/save", {
    method: "POST",
    body: JSON.stringify({
      domain: document.getElementById("pb-domain").value.trim(),
      apikey: document.getElementById("pb-key").value.trim(),
      secretapikey: document.getElementById("pb-secret").value.trim()
    })
  })).json();
  msg.className = "msg" + (r.ok ? "" : " err");
  msg.textContent = r.message;
}

async function loadPorkbunNS() {
  const msg = document.getElementById("pb-msg");
  msg.className = "msg"; msg.textContent = "Loading...";
  const r = await (await fetch("/api/porkbun/ns")).json();
  msg.className = "msg" + (r.ok ? "" : " err");
  msg.textContent = r.message;
  if (r.ns && r.ns.length) document.getElementById("pb-ns").value = r.ns.join("\n");
}

async function updateNS() {
  const msg = document.getElementById("pb-ns-msg");
  msg.className = "msg"; msg.textContent = "Updating...";
  const ns = document.getElementById("pb-ns").value.split(/\s+/).map(s => s.trim()).filter(Boolean);
  const r = await (await fetch("/api/porkbun/ns", {
    method: "POST", body: JSON.stringify({ ns })
  })).json();
  msg.className = "msg" + (r.ok ? "" : " err");
  msg.textContent = r.message;
}

async function restartSite() {
  const r = await (await fetch("/api/action", { method: "POST", body: JSON.stringify({ action: "restart_caddy" }) })).json();
  document.getElementById("site-msg").textContent = r.message;
  setTimeout(refresh, 800);
}

async function loadSite() {
  const r = await (await fetch("/api/index")).json();
  document.getElementById("site-html").value = r.content || "";
}

async function saveSite() {
  const r = await (await fetch("/api/index", {
    method: "POST", body: JSON.stringify({ content: document.getElementById("site-html").value })
  })).json();
  document.getElementById("edit-msg").textContent = r.message;
}

async function saveToken() {
  const token = document.getElementById("cf-token").value.trim();
  if (!token) return;
  const r = await (await fetch("/api/token", { method: "POST", body: JSON.stringify({ token }) })).json();
  document.getElementById("cf-token").value = "";
  document.getElementById("tun-msg").textContent = r.message;
  setTimeout(refresh, 1500);
}

async function startTunnel() {
  const r = await (await fetch("/api/action", { method: "POST", body: JSON.stringify({ action: "start_tunnel" }) })).json();
  document.getElementById("tun-msg").textContent = r.message;
  setTimeout(refresh, 1500);
}

async function stopTunnel() {
  const r = await (await fetch("/api/action", { method: "POST", body: JSON.stringify({ action: "stop_tunnel" }) })).json();
  document.getElementById("tun-msg").textContent = r.message;
  setTimeout(refresh, 800);
}

async function addMenu() {
  const name = document.getElementById("new-name").value.trim();
  const body = document.getElementById("new-body").value;
  if (!name) return;
  const r = await (await fetch("/api/menus", { method: "POST", body: JSON.stringify({ name, body }) })).json();
  document.getElementById("new-name").value = "";
  document.getElementById("new-body").value = "";
  await refresh();
  openTab("custom:" + r.id);
}

async function saveCustomMenu() {
  if (!activeCustomId) return;
  await fetch("/api/menus", {
    method: "PUT", body: JSON.stringify({ id: activeCustomId, body: document.getElementById("cust-body").value })
  });
  document.getElementById("cust-msg").textContent = "Saved!";
  refresh();
}

async function deleteCustomMenu() {
  if (!activeCustomId) return;
  await fetch("/api/menus?id=" + encodeURIComponent(activeCustomId), { method: "DELETE" });
  await refresh();
  openTab("porkbun");
}

refresh();
loadSite();
</script>
</body>
</html>
"""


class Handler(http.server.BaseHTTPRequestHandler):
    def _send(self, code, body, ctype="application/json"):
        data = body.encode() if isinstance(body, str) else body
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json(self):
        n = int(self.headers.get("Content-Length", "0"))
        return json.loads(self.rfile.read(n).decode() or "{}")

    def do_GET(self):
        if self.path == "/" or self.path.startswith("/?"):
            self._send(200, HTML, "text/html; charset=utf-8")
        elif self.path == "/api/status":
            self._send(200, json.dumps(get_status()))
        elif self.path == "/api/health":
            self._send(200, json.dumps(get_health()))
        elif self.path == "/api/visitors":
            self._send(200, json.dumps(get_visitors()))
        elif self.path == "/api/index":
            p = os.path.join(WWW, "index.html")
            txt = open(p, errors="ignore").read() if os.path.exists(p) else ""
            self._send(200, json.dumps({"content": txt}))
        elif self.path == "/api/porkbun/ns":
            pb = load_json(PORKBUN_FILE, {})
            if not pb.get("apikey") or not pb.get("secretapikey"):
                self._send(200, json.dumps({"ok": False, "message": "Paste & save your Porkbun keys first."}))
                return
            dom = pb.get("domain", "example.com")
            res = porkbun_api(f"domain/getNs/{dom}", {"apikey": pb["apikey"], "secretapikey": pb["secretapikey"]})
            if res.get("status") == "SUCCESS":
                ns = res.get("ns", [])
                self._send(200, json.dumps({"ok": True, "ns": ns, "message": "Current NS:\n" + "\n".join(ns)}))
            else:
                self._send(200, json.dumps({"ok": False, "message": res.get("message", "Error")}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        body = self._read_json()
        if self.path == "/api/porkbun/save":
            pb = load_json(PORKBUN_FILE, {})
            domain = body.get("domain") or pb.get("domain") or "example.com"
            apikey = body.get("apikey") or pb.get("apikey", "")
            secret = body.get("secretapikey") or pb.get("secretapikey", "")
            if not apikey or not secret:
                self._send(200, json.dumps({"ok": False, "message": "Paste both API Key and Secret Key."}))
                return
            save_json(PORKBUN_FILE, {"domain": domain, "apikey": apikey, "secretapikey": secret})
            res = porkbun_api("ping", {"apikey": apikey, "secretapikey": secret})
            if res.get("status") == "SUCCESS":
                self._send(200, json.dumps({"ok": True, "message": f"Connected! Porkbun OK (IP: {res.get('yourIp', '')})"}))
            else:
                self._send(200, json.dumps({"ok": False, "message": "Saved, but test failed: " + res.get("message", "unknown")}))
        elif self.path == "/api/porkbun/ns":
            pb = load_json(PORKBUN_FILE, {})
            ns = body.get("ns", [])
            if not pb.get("apikey") or len(ns) < 2:
                self._send(200, json.dumps({"ok": False, "message": "Save Porkbun keys and enter at least 2 nameservers."}))
                return
            dom = pb.get("domain", "example.com")
            res = porkbun_api(f"domain/updateNs/{dom}", {"apikey": pb["apikey"], "secretapikey": pb["secretapikey"], "ns": ns})
            ok = res.get("status") == "SUCCESS"
            self._send(200, json.dumps({"ok": ok, "message": "Nameservers updated!" if ok else res.get("message", "Error")}))
        elif self.path == "/api/action":
            act = body.get("action")
            if act == "restart_caddy":
                run(f"caddy stop 2>/dev/null || true; caddy start --config {CADDYFILE} --adapter caddyfile")
                self._send(200, json.dumps({"message": "Site restarted!"}))
            elif act == "start_tunnel":
                cfg = os.path.join(HOME, ".cloudflared", "config.yml")
                if os.path.exists(cfg):
                    run(f"pkill -f '[c]loudflared' 2>/dev/null || true; nohup cloudflared tunnel --no-autoupdate --config {cfg} run > {NAMED_LOG} 2>&1 < /dev/null &")
                    self._send(200, json.dumps({"message": "Tunnel started!"}))
                else:
                    self._send(200, json.dumps({"message": "No tunnel config found."}))
            elif act == "stop_tunnel":
                run("pkill -f '[c]loudflared' 2>/dev/null || true")
                self._send(200, json.dumps({"message": "Tunnel turned off."}))
            else:
                self._send(400, json.dumps({"message": "Unknown action"}))
        elif self.path == "/api/token":
            tok = body.get("token", "").strip()
            os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
            with open(TOKEN_FILE, "w") as f:
                f.write(tok)
            os.chmod(TOKEN_FILE, 0o600)
            run(f"pkill -f '[c]loudflared' 2>/dev/null || true; nohup cloudflared tunnel --no-autoupdate run --token \"$(cat {TOKEN_FILE})\" > {NAMED_LOG} 2>&1 < /dev/null &")
            self._send(200, json.dumps({"message": "Live! Tunnel started."}))
        elif self.path == "/api/index":
            with open(os.path.join(WWW, "index.html"), "w") as f:
                f.write(body.get("content", ""))
            self._send(200, json.dumps({"message": "Saved!"}))
        elif self.path == "/api/menus":
            menus = load_json(MENUS_FILE, [])
            mid = re.sub(r"[^a-z0-9]+", "-", body.get("name", "tab").lower()).strip("-") or "tab"
            mid = f"{mid}-{len(menus)+1}"
            menus.append({"id": mid, "name": body.get("name", "Tab")[:16], "body": body.get("body", "")})
            save_json(MENUS_FILE, menus)
            self._send(200, json.dumps({"id": mid}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_PUT(self):
        if self.path == "/api/menus":
            body = self._read_json()
            menus = load_json(MENUS_FILE, [])
            for m in menus:
                if m["id"] == body.get("id"):
                    m["body"] = body.get("body", "")
            save_json(MENUS_FILE, menus)
            self._send(200, json.dumps({"ok": True}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def do_DELETE(self):
        if self.path == "/api/visitors":
            open(ACCESS_LOG, "w").close()
            self._send(200, json.dumps({"ok": True}))
        elif self.path.startswith("/api/menus?id="):
            mid = self.path.split("id=", 1)[1]
            menus = [m for m in load_json(MENUS_FILE, []) if m["id"] != mid]
            save_json(MENUS_FILE, menus)
            self._send(200, json.dumps({"ok": True}))
        else:
            self._send(404, json.dumps({"error": "not found"}))

    def log_message(self, format, *args):
        pass


if __name__ == "__main__":
    socketserver.TCPServer.allow_reuse_address = True
    with socketserver.TCPServer(("0.0.0.0", 8090), Handler) as httpd:
        httpd.serve_forever()
