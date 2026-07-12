const socket = io();

const els = {
  pillDemo: document.getElementById("pill-demo"),
  pillRoot: document.getElementById("pill-root"),
  pillIface: document.getElementById("pill-iface"),
  pillState: document.getElementById("pill-state"),
  authCheckbox: document.getElementById("auth-checkbox"),
  networkBody: document.getElementById("network-table-body"),
  targetSummary: document.getElementById("target-summary"),
  btnScanStart: document.getElementById("btn-scan-start"),
  btnScanStop: document.getElementById("btn-scan-stop"),
  btnCaptureStart: document.getElementById("btn-capture-start"),
  btnCaptureStop: document.getElementById("btn-capture-stop"),
  btnCrackStart: document.getElementById("btn-crack-start"),
  btnClearLog: document.getElementById("btn-clear-log"),
  captureDuration: document.getElementById("capture-duration"),
  captureProgressBar: document.getElementById("capture-progress-bar"),
  handshakeStatus: document.getElementById("handshake-status"),
  wordlistPath: document.getElementById("wordlist-path"),
  crackResult: document.getElementById("crack-result"),
  terminal: document.getElementById("terminal"),
};

let selectedTarget = null; // { bssid, essid, channel }
let handshakeCaptured = false;

function appendLog(message, level = "info") {
  const line = document.createElement("div");
  line.className = `log-line log-${level}`;
  const ts = new Date().toLocaleTimeString();
  line.textContent = `[${ts}] ${message}`;
  els.terminal.appendChild(line);
  els.terminal.scrollTop = els.terminal.scrollHeight;
}

function isAuthorized() {
  if (!els.authCheckbox.checked) {
    appendLog("Blocked: check the authorization box before starting an attack.", "error");
    return false;
  }
  return true;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    appendLog(data.error || `Request failed: ${path}`, "error");
    throw new Error(data.error || "request failed");
  }
  return data;
}

// ---------- status ----------

async function refreshStatus() {
  try {
    const res = await fetch("/api/status");
    const s = await res.json();
    els.pillDemo.classList.toggle("hidden", !s.demo);
    els.pillRoot.textContent = s.is_root ? "root: yes" : "root: no";
    els.pillRoot.className = "pill " + (s.is_root ? "ok" : "bad");
    els.pillIface.textContent = `iface: ${s.interface} → ${s.monitor_interface}`;
    if (s.cracking) {
      els.pillState.textContent = "cracking";
      els.pillState.className = "pill active";
    } else if (s.capturing) {
      els.pillState.textContent = "capturing";
      els.pillState.className = "pill active";
    } else if (s.scanning) {
      els.pillState.textContent = "scanning";
      els.pillState.className = "pill active";
    } else {
      els.pillState.textContent = "idle";
      els.pillState.className = "pill";
    }
  } catch (e) {
    els.pillRoot.textContent = "root: unknown";
  }
}
refreshStatus();
setInterval(refreshStatus, 4000);

// ---------- scan ----------

els.btnScanStart.addEventListener("click", async () => {
  if (!isAuthorized()) return;
  await api("/api/scan/start");
  els.btnScanStart.disabled = true;
  els.btnScanStop.disabled = false;
  els.networkBody.innerHTML = `<tr><td colspan="6" class="td text-center text-slate-600 py-6">Scanning…</td></tr>`;
});

els.btnScanStop.addEventListener("click", async () => {
  await api("/api/scan/stop");
  els.btnScanStart.disabled = false;
  els.btnScanStop.disabled = true;
});

function renderNetworks(networks) {
  if (!networks.length) {
    els.networkBody.innerHTML = `<tr><td colspan="6" class="td text-center text-slate-600 py-6">No networks found yet…</td></tr>`;
    return;
  }
  els.networkBody.innerHTML = "";
  networks
    .slice()
    .sort((a, b) => parseInt(b.power || -100) - parseInt(a.power || -100))
    .forEach((n) => {
      const row = document.createElement("tr");
      row.className = "network-row" + (selectedTarget && selectedTarget.bssid === n.bssid ? " selected" : "");
      row.innerHTML = `
        <td class="td">${n.essid || "<hidden>"}</td>
        <td class="td font-mono text-xs">${n.bssid}</td>
        <td class="td">${n.channel}</td>
        <td class="td">${n.power}</td>
        <td class="td">${n.privacy}</td>
        <td class="td"><button class="btn-secondary text-xs">Select</button></td>
      `;
      row.addEventListener("click", () => selectTarget(n));
      els.networkBody.appendChild(row);
    });
}

function selectTarget(n) {
  selectedTarget = n;
  handshakeCaptured = false;
  els.targetSummary.innerHTML = `Target: <span class="text-emerald-400 font-mono">${n.bssid}</span> — ${n.essid || "(hidden)"} — channel ${n.channel}`;
  els.btnCaptureStart.disabled = false;
  els.handshakeStatus.textContent = "";
  els.btnCrackStart.disabled = true;
  renderNetworks(lastNetworks);
}

let lastNetworks = [];
socket.on("networks", (networks) => {
  lastNetworks = networks;
  renderNetworks(networks);
});

// ---------- capture ----------

els.btnCaptureStart.addEventListener("click", async () => {
  if (!isAuthorized()) return;
  if (!selectedTarget) return;
  const duration = parseInt(els.captureDuration.value || "90", 10);
  await api("/api/capture/start", {
    body: JSON.stringify({
      bssid: selectedTarget.bssid,
      channel: selectedTarget.channel,
      duration,
      authorized: true,
    }),
  });
  els.btnCaptureStart.disabled = true;
  els.btnCaptureStop.disabled = false;
  els.captureProgressBar.style.width = "0%";
  els.handshakeStatus.innerHTML = `<span class="text-slate-500">Capturing… deauth running every 5s.</span>`;
});

els.btnCaptureStop.addEventListener("click", async () => {
  await api("/api/capture/stop");
});

socket.on("capture_progress", ({ elapsed, duration }) => {
  const pct = Math.min(100, (elapsed / duration) * 100);
  els.captureProgressBar.style.width = pct.toFixed(1) + "%";
});

socket.on("capture_log", ({ line }) => appendLog(line, "info"));

socket.on("handshake", () => {
  handshakeCaptured = true;
  els.handshakeStatus.innerHTML = `<span class="text-emerald-400">✔ WPA handshake captured</span>`;
  els.btnCrackStart.disabled = false;
});

socket.on("capture_done", () => {
  els.btnCaptureStart.disabled = false;
  els.btnCaptureStop.disabled = true;
  if (!handshakeCaptured) {
    els.handshakeStatus.innerHTML = `<span class="text-amber-400">No handshake detected — try again or increase duration.</span>`;
  }
});

// ---------- crack ----------

els.btnCrackStart.addEventListener("click", async () => {
  if (!selectedTarget) return;
  const wordlist = els.wordlistPath.value.trim();
  if (!wordlist) {
    appendLog("Enter a wordlist path first.", "error");
    return;
  }
  els.crackResult.innerHTML = "";
  els.btnCrackStart.disabled = true;
  await api("/api/crack/start", {
    body: JSON.stringify({ wordlist, bssid: selectedTarget.bssid }),
  });
});

socket.on("crack_log", ({ line }) => appendLog(line, "info"));

socket.on("crack_done", ({ found, key }) => {
  els.btnCrackStart.disabled = false;
  if (found) {
    els.crackResult.innerHTML = `<div class="mt-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 px-4 py-3 text-emerald-300 text-sm">Key found: <span class="font-mono font-semibold">${key}</span></div>`;
  } else {
    els.crackResult.innerHTML = `<div class="mt-2 rounded-lg border border-amber-500/30 bg-amber-500/10 px-4 py-3 text-amber-300 text-sm">Key not found in wordlist.</div>`;
  }
});

// ---------- log ----------

socket.on("log", ({ message, level }) => appendLog(message, level));
els.btnClearLog.addEventListener("click", () => (els.terminal.innerHTML = ""));

appendLog("Connected to TheCracker control panel.", "success");
