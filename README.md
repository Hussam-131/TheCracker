# TheCracker

A Python-based WPA/WPA2 Wi-Fi handshake capture and cracking tool built for **authorized penetration testing and CTF lab environments**. It automates the full pipeline: network scanning, deauthentication-forced handshake capture, and dictionary-based password cracking — all using the industry-standard `aircrack-ng` suite.

> **Legal Disclaimer:** This tool is intended for use only on networks you own or have explicit written permission to test. Unauthorized use against networks you do not own is illegal.

---

## Features

- Scan nearby Wi-Fi networks in monitor mode
- Capture WPA/WPA2 4-way handshakes automatically
- Continuous deauthentication attack (every 5 seconds) to force client reconnection and trigger handshake
- Concurrent capture and deauth using Python threading
- Dictionary-based password cracking via `aircrack-ng`
- Clean shutdown on `Ctrl+C` — no zombie processes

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
- Python 3.x (no third-party packages needed — uses stdlib only)

---

## Installation

```bash
git clone https://github.com/YOUR_USERNAME/TheCracker.git
cd TheCracker
```

No `pip install` step is needed — the script has no third-party dependencies.

---

## Usage

Run the script as **root** (required for monitor mode and packet injection):

```bash
sudo python3 TheCracker.py
```

### Step-by-step flow

1. **Network scan** — `airodump-ng` launches automatically and displays nearby networks.
   Press `Ctrl+C` when you have identified your target.

2. **Enter target details** — you will be prompted for:
   ```
   Enter BSSID of target network:   e.g., AA:BB:CC:DD:EE:FF
   Enter channel of target network: e.g., 6
   ```

3. **Handshake capture** — the tool captures traffic for **90 seconds** while simultaneously sending deauth packets every 5 seconds to force a handshake.

4. **Enter wordlist path** — you will be prompted for:
   ```
   Enter path to wordlist (e.g., /usr/share/wordlists/rockyou.txt):
   ```

5. **Cracking** — `aircrack-ng` performs a dictionary attack against the captured handshake file (`handshake_capture-01.cap`).

### Example session

```
[*] Scanning networks... (Press Ctrl+C to stop)
^C

After scanning, enter the target info:
Enter BSSID of target network: AA:BB:CC:DD:EE:FF
Enter channel of target network: 6
[*] Starting handshake capture for 90 seconds...
[*] Sending deauth to all clients...
...
[*] Capture stopped.
Enter path to wordlist (e.g., /usr/share/wordlists/rockyou.txt): /usr/share/wordlists/rockyou.txt
[*] Cracking handshake_capture-01.cap...
```

---

## Configuration

The wireless interface is hardcoded at the top of the script:

```python
interface = "wlan0"
```

If your adapter uses a different interface name (e.g., `wlan1`), edit this line before running.

The monitor mode interface is derived automatically as `wlan0mon`.

> **Note:** You must enable monitor mode on your interface before running the script:
> ```bash
> sudo airmon-ng start wlan0
> ```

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
