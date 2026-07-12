# TheCracker — Web Control Panel

A local browser-based dashboard for TheCracker, built on the same
`airodump-ng` / `aireplay-ng` / `aircrack-ng` workflow as `TheCracker.py`,
with live-streamed scan results, capture progress, and crack output.

> Same legal scope as the CLI tool: **only use against networks you own or
> have explicit written authorization to test.**

## Prerequisites

- Linux with `aircrack-ng` installed (`sudo apt install aircrack-ng`)
- A wireless adapter that supports monitor mode + injection, already in
  monitor mode (`sudo airmon-ng start wlan0`)
- Python 3.9+

## Install & run

```bash
cd webapp
pip install -r requirements.txt
sudo python3 server.py
```

Open `http://127.0.0.1:8000` in a browser. The interface name defaults to
`wlan0` (→ `wlan0mon`); override with:

```bash
sudo CRACKER_IFACE=wlan1 python3 server.py
```

## Flow

1. Check the authorization checkbox at the top of the page.
2. **Scan** — start/stop a live network scan; click a row to select a target.
3. **Capture** — set a duration and start the handshake capture; deauth runs
   automatically every 5 seconds in the background. The live log panel shows
   raw tool output and flags when a handshake is captured.
4. **Crack** — once a handshake is captured, point at a wordlist
   (e.g. `/usr/share/wordlists/rockyou.txt`) and start the dictionary attack.
   Result (key found / not found) is shown live.

## Architecture

- `core.py` — `Engine` class wrapping the three subprocess stages
  (scan/capture+deauth/crack) with a callback-based event system instead of
  writing straight to the terminal.
- `server.py` — Flask + Flask-SocketIO app exposing REST endpoints to
  start/stop each stage and forwarding `Engine` events to the browser over
  WebSockets.
- `static/` — vanilla HTML/CSS/JS frontend (Tailwind + Socket.IO via CDN,
  no build step).
