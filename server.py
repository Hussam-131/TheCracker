"""
Flask + Socket.IO server for TheCracker web UI.

Run as root on Linux with a monitor-mode-capable wireless adapter:
    sudo python3 server.py

Or, with no adapter/root/Linux at all, run in demo mode to explore the UI
with simulated scan/capture/crack data:
    CRACKER_DEMO=1 python3 server.py

Then open http://127.0.0.1:8000 in a browser.
"""

import os

from flask import Flask, jsonify, request, send_from_directory
from flask_socketio import SocketIO

from core import Engine
from demo_core import DemoEngine

DEMO_MODE = os.environ.get("CRACKER_DEMO", "").lower() in ("1", "true", "yes")

app = Flask(__name__, static_folder="static", static_url_path="")
app.config["SECRET_KEY"] = os.urandom(24)
socketio = SocketIO(app, cors_allowed_origins="*", async_mode="threading")

engine_cls = DemoEngine if DEMO_MODE else Engine
engine = engine_cls(interface=os.environ.get("CRACKER_IFACE", "wlan0"))
engine.on_event(lambda event, data: socketio.emit(event, data))


@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/api/status")
def status():
    return jsonify(engine.status())


@app.route("/api/monitor/start", methods=["POST"])
def monitor_start():
    engine.start_monitor_mode()
    return jsonify({"ok": True})


@app.route("/api/monitor/stop", methods=["POST"])
def monitor_stop():
    engine.stop_monitor_mode()
    return jsonify({"ok": True})


@app.route("/api/scan/start", methods=["POST"])
def scan_start():
    engine.start_scan()
    return jsonify({"ok": True})


@app.route("/api/scan/stop", methods=["POST"])
def scan_stop():
    engine.stop_scan()
    return jsonify({"ok": True})


@app.route("/api/capture/start", methods=["POST"])
def capture_start():
    data = request.get_json(force=True) or {}
    if not data.get("authorized"):
        return jsonify({"error": "You must confirm authorization before starting an attack."}), 403
    if not data.get("bssid") or not data.get("channel"):
        return jsonify({"error": "bssid and channel are required"}), 400

    engine.start_capture(
        bssid=data["bssid"],
        channel=data["channel"],
        duration=int(data.get("duration", 90)),
    )
    return jsonify({"ok": True})


@app.route("/api/capture/stop", methods=["POST"])
def capture_stop():
    engine.stop_capture()
    return jsonify({"ok": True})


@app.route("/api/crack/start", methods=["POST"])
def crack_start():
    data = request.get_json(force=True) or {}
    if not data.get("wordlist") or not data.get("bssid"):
        return jsonify({"error": "wordlist and bssid are required"}), 400
    if not DEMO_MODE and not os.path.isfile(data["wordlist"]):
        return jsonify({"error": f"Wordlist not found: {data['wordlist']}"}), 400

    engine.start_crack(wordlist=data["wordlist"], bssid=data["bssid"])
    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("CRACKER_PORT", 8000))
    socketio.run(app, host="127.0.0.1", port=port, allow_unsafe_werkzeug=True)
