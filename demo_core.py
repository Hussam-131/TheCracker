"""
Fake Engine for exercising the TheCracker web UI without real hardware.

Mirrors the public interface of core.Engine (on_event/status/start_*/stop_*)
but never shells out to airodump-ng/aireplay-ng/aircrack-ng — every network,
log line, and crack result is simulated. Useful for viewing/demoing the
dashboard on a machine with no wireless adapter, no root, and no Linux.
"""

import random
import threading
import time

FAKE_NETWORKS = [
    {"bssid": "AA:11:22:33:44:01", "essid": "HomeNetwork_5G", "channel": "36", "privacy": "WPA2"},
    {"bssid": "AA:11:22:33:44:02", "essid": "CoffeeShop_WiFi", "channel": "6", "privacy": "WPA2"},
    {"bssid": "AA:11:22:33:44:03", "essid": "NETGEAR23", "channel": "11", "privacy": "WPA2"},
    {"bssid": "AA:11:22:33:44:04", "essid": "", "channel": "1", "privacy": "WPA2"},
    {"bssid": "AA:11:22:33:44:05", "essid": "Neighbor_2.4GHz", "channel": "3", "privacy": "WPA2"},
    {"bssid": "AA:11:22:33:44:06", "essid": "TP-Link_Guest", "channel": "9", "privacy": "OPN"},
]

FAKE_CRACK_KEY = "letmein123"


class DemoEngine:
    def __init__(self, interface="wlan0"):
        self.interface = interface
        self.monitor_interface = interface + "mon"
        self.output_file = "handshake_capture"

        self._handlers = []
        self.scanning = False
        self.capturing = False
        self.cracking = False
        self.scan_stop = threading.Event()
        self.capture_stop = threading.Event()

    # ---------- eventing ----------

    def on_event(self, callback):
        self._handlers.append(callback)

    def emit(self, event, data):
        for handler in self._handlers:
            try:
                handler(event, data)
            except Exception:
                pass

    def log(self, message, level="info"):
        self.emit("log", {"message": message, "level": level, "ts": time.time()})

    # ---------- status ----------

    def status(self):
        return {
            "interface": self.interface,
            "monitor_interface": self.monitor_interface,
            "is_root": True,
            "scanning": self.scanning,
            "capturing": self.capturing,
            "cracking": self.cracking,
            "demo": True,
        }

    # ---------- monitor mode (no-op) ----------

    def start_monitor_mode(self):
        self.log(f"[demo] Simulating monitor mode on {self.interface}...")
        self.log(f"[demo] Monitor interface is now {self.monitor_interface}")

    def stop_monitor_mode(self):
        self.log(f"[demo] Simulating stopping monitor mode on {self.monitor_interface}...")

    # ---------- scanning ----------

    def start_scan(self, scan_dir=None):
        if self.scanning:
            return
        self.scanning = True
        self.scan_stop.clear()
        self.log("[demo] Starting simulated network scan...")
        threading.Thread(target=self._run_scan, daemon=True).start()

    def _run_scan(self):
        revealed = []
        pool = FAKE_NETWORKS[:]
        random.shuffle(pool)
        for net in pool:
            if self.scan_stop.is_set():
                return
            time.sleep(random.uniform(0.8, 1.6))
            revealed.append(net)
            self.emit("networks", self._jitter(revealed))
        while not self.scan_stop.is_set():
            time.sleep(2)
            self.emit("networks", self._jitter(revealed))

    def _jitter(self, networks):
        out = []
        for n in networks:
            d = dict(n)
            d["power"] = str(-random.randint(30, 85))
            out.append(d)
        return out

    def stop_scan(self):
        self.scan_stop.set()
        self.scanning = False
        self.log("[demo] Scan stopped.")

    # ---------- capture + deauth ----------

    def start_capture(self, bssid, channel, duration=90, output_file="handshake_capture"):
        if self.capturing:
            return
        self.capturing = True
        self.capture_stop.clear()
        self.output_file = output_file
        self.log(f"[demo] Starting {duration}s simulated handshake capture on {bssid} (channel {channel})...")
        threading.Thread(target=self._run_capture, args=(bssid, duration), daemon=True).start()

    def _run_capture(self, bssid, duration):
        start = time.time()
        handshake_at = duration * random.uniform(0.4, 0.7)
        handshake_sent = False
        next_deauth = 0.0

        while not self.capture_stop.is_set():
            elapsed = time.time() - start
            if elapsed >= duration:
                break
            self.emit("capture_progress", {"elapsed": elapsed, "duration": duration})

            if elapsed >= next_deauth:
                self.log("[demo] Sending deauth burst to clients...")
                self.emit("capture_log", {"line": f"[demo] aireplay-ng --deauth 10 -a {bssid}"})
                next_deauth += 5

            if elapsed >= handshake_at and not handshake_sent:
                handshake_sent = True
                self.emit("handshake", {"info": f"WPA handshake: {bssid}"})
                self.emit("capture_log", {"line": f"[demo] WPA handshake: {bssid}"})
                self.log("[demo] WPA handshake captured! (simulated)", level="success")

            time.sleep(1)

        self.capturing = False
        self.capture_stop.set()
        self.log("[demo] Capture stopped.")
        self.emit("capture_done", {"output_file": self.output_file})

    def stop_capture(self):
        self.capture_stop.set()

    # ---------- cracking ----------

    def start_crack(self, wordlist, bssid, output_file=None):
        if self.cracking:
            return
        self.cracking = True
        self.log(f"[demo] Starting simulated dictionary crack using {wordlist}...")
        threading.Thread(target=self._run_crack, daemon=True).start()

    def _run_crack(self):
        for line in (
            "Opening handshake_capture-01.cap",
            "Read 842 packets.",
            "   1 potential target",
            "Starting dictionary attack...",
        ):
            self.emit("crack_log", {"line": f"[demo] {line}"})
            time.sleep(0.6)

        for pct in (15, 40, 68, 91):
            self.emit("crack_log", {"line": f"[demo] {pct}% of wordlist tested..."})
            time.sleep(0.5)

        self.emit("crack_log", {"line": f"[demo] KEY FOUND! [ {FAKE_CRACK_KEY} ]"})
        self.cracking = False
        self.emit("crack_done", {"found": True, "key": FAKE_CRACK_KEY})
        self.log(f"[demo] Key found: {FAKE_CRACK_KEY} (simulated result, not real)", level="success")

    def stop_all(self):
        self.scan_stop.set()
        self.capture_stop.set()
