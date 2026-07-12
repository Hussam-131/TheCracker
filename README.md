# TheCracker

A Python-based WPA/WPA2 Wi-Fi handshake capture and cracking tool built for **authorized penetration testing and CTF lab environments**, with a local browser dashboard on top of `aircrack-ng`. It automates the full pipeline: network scanning, deauthentication-forced handshake capture, and dictionary-based password cracking — with live-streamed progress instead of a sequential terminal prompt flow.

> **Legal Disclaimer:** This tool is intended for use only on networks you own or have explicit written permission to test. Unauthorized use against networks you do not own is illegal.

---

## Features

- Web dashboard: scan, select a target, capture, and crack — all from a browser
- Live-streamed network scan results, capture progress, and crack output over WebSockets
- Continuous deauthentication attack (every 5 seconds) to force client reconnection and trigger a handshake
- Explicit authorization gate in the UI before any attack action is allowed
- Dictionary-based password cracking via `aircrack-ng`
- Clean shutdown on stop — no zombie processes

---

## Prerequisites

### OS
- **Linux only** (Kali Linux or any Debian-based distro recommended)

### Hardware
- A wireless network adapter that supports **monitor mode** and **packet injection**

### System Packages
```bash
sudo apt update
sudo apt install aircrack-ng
```

The `aircrack-ng` package includes all three required tools:
| Tool | Purpose |
|---|---|
| `airodump-ng` | Network scanning and packet capture |
| `aireplay-ng` | Deauthentication packet injection |
| `aircrack-ng` | Dictionary-based WPA handshake cracking |

### Python
- Python 3.9+
- `flask` and `flask-socketio` (see `requirements.txt`)

---

## Installation

```bash
git clone https://github.com/Hussam-131/TheCracker.git
cd TheCracker
pip install -r requirements.txt
```

---

## Usage

You must enable monitor mode on your interface before running the app:
```bash
sudo airmon-ng start wlan0
```

Run the app as **root** (required for monitor mode and packet injection):
```bash
sudo python3 server.py
```

Then open `http://127.0.0.1:8000` in a browser. The interface name defaults to `wlan0` (→ `wlan0mon`); override with:
```bash
sudo CRACKER_IFACE=wlan1 python3 server.py
```

### Flow

1. Check the authorization checkbox at the top of the page.
2. **Scan** — start/stop a live network scan; click a row to select a target.
3. **Capture** — set a duration (default 90s) and start the handshake capture; deauth runs automatically every 5 seconds in the background. The live log panel shows raw tool output and flags when a handshake is captured.
4. **Crack** — once a handshake is captured, point at a wordlist (e.g. `/usr/share/wordlists/rockyou.txt`) and start the dictionary attack. Result (key found / not found) is shown live.

---

## Demo mode (no adapter, no root, no Linux required)

To explore the dashboard without any wireless hardware, run the server with
`CRACKER_DEMO=1`. This swaps in a fake engine that never shells out to
`airodump-ng`/`aireplay-ng`/`aircrack-ng` — scan results, capture progress,
and the crack result are all simulated:

```bash
CRACKER_DEMO=1 python3 server.py
```

No `sudo` needed. A purple "demo mode" badge appears in the header, and log
lines are prefixed with `[demo]` so simulated output is never mistaken for a
real result.

---

## Architecture

- `core.py` — `Engine` class wrapping the scan / capture+deauth / crack subprocess stages with a callback-based event system instead of writing straight to the terminal.
- `demo_core.py` — `DemoEngine`, a drop-in fake used by demo mode; same interface as `Engine`, but simulates all data instead of shelling out.
- `server.py` — Flask + Flask-SocketIO app exposing REST endpoints to start/stop each stage and forwarding engine events to the browser over WebSockets.
- `static/` — vanilla HTML/CSS/JS frontend (Tailwind + Socket.IO via CDN, no build step).

---

## Output Files

The captured handshake is saved as:
```
handshake_capture-01.cap
```
in the current working directory. These files are excluded from version control via `.gitignore`.

---

## License

This project is licensed under the [MIT License](LICENSE).
