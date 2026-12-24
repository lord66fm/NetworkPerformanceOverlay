import json
import re
import subprocess
import threading
import time
from dataclasses import dataclass, asdict
from typing import Optional

from PySide6.QtCore import QObject, Signal

PUBLIC_TARGET = "1.1.1.1"
PROBE_TIMEOUT_MS = 1200
REFRESH_SECONDS = 2.0

@dataclass
class Probe:
    latency_ms: Optional[int] = None
    loss: bool = True

@dataclass
class AdapterResult:
    name: str
    kind: str
    gateway: Probe
    internet: Probe

class NetworkMonitor(QObject):
    updated = Signal(list)

    def __init__(self):
        super().__init__()
        self._stop = threading.Event()
        self._thread = None

    def start(self):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def stop(self):
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=3)

    @staticmethod
    def _get_adapters():
        """Read active IPv4 adapters and their default gateways via Windows PowerShell."""
        ps = r"""
        $items = Get-NetIPConfiguration |
          Where-Object { $_.NetAdapter.Status -eq 'Up' -and $_.IPv4Address -and $_.IPv4DefaultGateway } |
          ForEach-Object {
            [PSCustomObject]@{
              name = $_.InterfaceAlias
              index = $_.InterfaceIndex
              ip = $_.IPv4Address[0].IPAddress
              gateway = $_.IPv4DefaultGateway[0].NextHop
              description = $_.NetAdapter.InterfaceDescription
            }
          }
        ConvertTo-Json -InputObject @($items) -Compress
        """
        try:
            p = subprocess.run(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps],
                capture_output=True, text=True, timeout=5, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            if p.returncode != 0 or not p.stdout.strip():
                return []
            data = json.loads(p.stdout.strip())
            if isinstance(data, dict):
                data = [data]
            return [x for x in data if x.get("ip") and x.get("gateway")]
        except Exception:
            return []

    @staticmethod
    def _kind(name, description=""):
        value = (name + " " + description).lower()
        if any(x in value for x in ("wi-fi", "wifi", "wireless", "wlan", "802.11")):
            return "WIFI"
        if any(x in value for x in ("ethernet", "gbe", "gigabit", "lan")):
            return "ETH"
        return "NET"

    @staticmethod
    def _ping(source_ip, target):
        # -S binds the probe to the selected adapter's local IPv4 address.
        cmd = ["ping.exe", "-4", "-n", "1", "-w", str(PROBE_TIMEOUT_MS), "-S", source_ip, target]
        try:
            p = subprocess.run(
                cmd, capture_output=True, text=True, timeout=(PROBE_TIMEOUT_MS / 1000) + 1,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)
            )
            output = (p.stdout or "") + "\n" + (p.stderr or "")
            if p.returncode != 0:
                return Probe(None, True)
            if re.search(r"<\s*1\s*ms", output, re.IGNORECASE):
                return Probe(0, False)
            match = re.search(r"(?:time|waktu)\s*[=<]\s*(\d+)\s*ms", output, re.IGNORECASE)
            if match:
                return Probe(int(match.group(1)), False)
            # Successful replies can be localized differently; TTL is a useful fallback.
            if re.search(r"\bTTL\s*=", output, re.IGNORECASE):
                return Probe(None, False)
            return Probe(None, True)
        except Exception:
            return Probe(None, True)

    def _probe_adapter(self, item):
        source = item["ip"]
        gateway = item["gateway"]
        description = item.get("description", "")
        return AdapterResult(
            name=item["name"],
            kind=self._kind(item["name"], description),
            gateway=self._ping(source, gateway),
            internet=self._ping(source, PUBLIC_TARGET)
        )

    def _run(self):
        while not self._stop.is_set():
            started = time.monotonic()
            adapters = self._get_adapters()
            results = []
            # One worker per adapter, so a slow Wi-Fi probe does not delay Ethernet.
            threads = []
            lock = threading.Lock()

            def work(item):
                result = self._probe_adapter(item)
                with lock:
                    results.append(result)

            for item in adapters:
                t = threading.Thread(target=work, args=(item,), daemon=True)
                t.start()
                threads.append(t)
            for t in threads:
                t.join(timeout=3)

            order = {"ETH": 0, "WIFI": 1}
            results.sort(key=lambda r: (order.get(r.kind, 2), r.name.lower()))
            self.updated.emit([
                {
                    "name": r.name, "kind": r.kind,
                    "gateway": asdict(r.gateway), "internet": asdict(r.internet)
                } for r in results
            ])

            remaining = max(0.2, REFRESH_SECONDS - (time.monotonic() - started))
            self._stop.wait(remaining)
