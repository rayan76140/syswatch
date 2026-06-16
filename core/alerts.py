#!/usr/bin/env python3
"""
SysWatch - Alert Engine
Triggers alerts when metrics exceed configurable thresholds.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Callable
from core.collector import CPUMetrics, MemoryMetrics, DiskMetrics


# ─── Thresholds ───────────────────────────────────────────────────────────────

@dataclass
class Thresholds:
    cpu_percent: float        = 85.0
    memory_percent: float     = 90.0
    disk_percent: float       = 90.0
    swap_percent: float       = 70.0
    cpu_temp_celsius: float   = 80.0


# ─── Alert ────────────────────────────────────────────────────────────────────

@dataclass
class Alert:
    level: str          # 'WARNING' | 'CRITICAL'
    category: str       # 'CPU' | 'MEMORY' | 'DISK' | 'NETWORK'
    message: str
    value: float
    threshold: float
    timestamp: str = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now().isoformat()

    def __str__(self):
        return (f"[{self.level}] {self.category} — {self.message} "
                f"(value={self.value}, threshold={self.threshold})")


# ─── Alert Engine ─────────────────────────────────────────────────────────────

class AlertEngine:
    """Evaluates metrics against thresholds and fires callbacks."""

    def __init__(self, thresholds: Thresholds = None):
        self.thresholds = thresholds or Thresholds()
        self._callbacks: list[Callable[[Alert], None]] = []

    def register(self, callback: Callable[[Alert], None]):
        """Register a callback to be called on each alert."""
        self._callbacks.append(callback)

    def _fire(self, alert: Alert):
        for cb in self._callbacks:
            cb(alert)

    def check_cpu(self, cpu: CPUMetrics) -> list[Alert]:
        alerts = []
        t = self.thresholds

        if cpu.percent >= t.cpu_percent:
            level = 'CRITICAL' if cpu.percent >= 95 else 'WARNING'
            a = Alert(level, 'CPU',
                      f"CPU usage at {cpu.percent}%",
                      cpu.percent, t.cpu_percent)
            alerts.append(a); self._fire(a)

        if cpu.temp_celsius and cpu.temp_celsius >= t.cpu_temp_celsius:
            level = 'CRITICAL' if cpu.temp_celsius >= 90 else 'WARNING'
            a = Alert(level, 'CPU',
                      f"CPU temperature at {cpu.temp_celsius}°C",
                      cpu.temp_celsius, t.cpu_temp_celsius)
            alerts.append(a); self._fire(a)

        return alerts

    def check_memory(self, mem: MemoryMetrics) -> list[Alert]:
        alerts = []
        t = self.thresholds

        if mem.percent >= t.memory_percent:
            level = 'CRITICAL' if mem.percent >= 95 else 'WARNING'
            a = Alert(level, 'MEMORY',
                      f"RAM usage at {mem.percent}% ({mem.used_gb}/{mem.total_gb} GB)",
                      mem.percent, t.memory_percent)
            alerts.append(a); self._fire(a)

        if mem.swap_percent >= t.swap_percent:
            a = Alert('WARNING', 'MEMORY',
                      f"Swap usage at {mem.swap_percent}%",
                      mem.swap_percent, t.swap_percent)
            alerts.append(a); self._fire(a)

        return alerts

    def check_disks(self, disks: list[DiskMetrics]) -> list[Alert]:
        alerts = []
        t = self.thresholds

        for disk in disks:
            if disk.percent >= t.disk_percent:
                level = 'CRITICAL' if disk.percent >= 95 else 'WARNING'
                a = Alert(level, 'DISK',
                          f"{disk.mountpoint} at {disk.percent}% "
                          f"({disk.used_gb}/{disk.total_gb} GB)",
                          disk.percent, t.disk_percent)
                alerts.append(a); self._fire(a)

        return alerts

    def evaluate(self, snapshot: dict) -> list[Alert]:
        """Run all checks on a full snapshot."""
        all_alerts = []
        all_alerts += self.check_cpu(snapshot['cpu'])
        all_alerts += self.check_memory(snapshot['memory'])
        all_alerts += self.check_disks(snapshot['disks'])
        return all_alerts
