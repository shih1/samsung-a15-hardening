#!/data/data/com.termux/files/usr/bin/bash
# Run inside Termux (F-Droid build) on a non-rooted Android phone to turn it
# into a portable ~2W web server (Caddy + OpenSSH + cloudflared + Site Manager).
set -euo pipefail

DOMAIN="${1:-example.com}"

echo "=== 1. Installing packages ==="
yes | pkg update -y || true
pkg install -y caddy openssh cloudflared rsync python

echo "=== 2. Preparing site directory (~/www/${DOMAIN}) ==="
mkdir -p "$HOME/www/${DOMAIN}" "$HOME/site-manager" "$HOME/.cloudflared" "$HOME/.termux/boot"
if [ ! -f "$HOME/www/${DOMAIN}/index.html" ]; then
  echo "<h1>Hello from Pocket Server (${DOMAIN})</h1>" > "$HOME/www/${DOMAIN}/index.html"
fi

echo "=== 3. Writing ~/Caddyfile (port 8080 + JSON access log) ==="
cat << CADDY > "$HOME/Caddyfile"
:8080 {
    root * $HOME/www/${DOMAIN}
    file_server
    encode gzip zstd
    log {
        output file $HOME/caddy-access.log
        format json
    }
}
CADDY

echo "=== 4. Writing Termux:Boot auto-start script ==="
cat << 'BOOT' > "$HOME/.termux/boot/start-server.sh"
#!/data/data/com.termux/files/usr/bin/bash
termux-wake-lock
sshd
caddy start --config ~/Caddyfile --adapter caddyfile
nohup python3 ~/site-manager/server.py > ~/site-manager/manager.log 2>&1 < /dev/null &
if [ -f ~/.cloudflared/config.yml ]; then
  nohup cloudflared tunnel --no-autoupdate --config ~/.cloudflared/config.yml run > ~/cloudflared.log 2>&1 < /dev/null &
elif [ -f ~/.cloudflared/token ]; then
  nohup cloudflared tunnel --no-autoupdate run --token "$(cat ~/.cloudflared/token)" > ~/cloudflared.log 2>&1 < /dev/null &
fi
BOOT
chmod +x "$HOME/.termux/boot/start-server.sh"

echo "=== 5. Starting sshd + Caddy ==="
termux-wake-lock || true
sshd || true
caddy stop 2>/dev/null || true
caddy start --config "$HOME/Caddyfile" --adapter caddyfile

echo "Done! Copy site_manager_server.py to ~/site-manager/server.py and run:"
echo "  nohup python3 ~/site-manager/server.py > ~/site-manager/manager.log 2>&1 < /dev/null &"
echo "To connect Cloudflare Tunnel with zero billing info:"
echo "  cloudflared tunnel login"
echo "  cloudflared tunnel create yo-website"
echo "  cloudflared tunnel route dns yo-website ${DOMAIN}"
