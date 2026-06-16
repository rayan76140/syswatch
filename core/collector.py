#!/usr/bin/env python3
"""
SysWatch - System Metrics Collector
Collects CPU, RAM, Disk, Network and Process metrics using psutil.
"""

import psutil
import platform
import socket
import time
from datetime import datetime
from dataclasses import dataclass, field
from typing import Optional


# ─── Data classes ─────────────────────────────────────────────────────────────

@dataclass
class CPUMetrics:
    percent: float
    per_core: list[float]
    freq_mhz: Optional[float]
    temp_celsius: Optional[float]
    ctx_switches: int
    interrupts: int
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class MemoryMetrics:
    total_gb: float
    used_gb: float
    available_gb: float
    percent: float
    swap_total_gb: float
    swap_used_gb: float
    swap_percent: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class DiskMetrics:
    device: str
    mountpoint: str
    fstype: str
    total_gb: float
    used_gb: float
    free_gb: float
    percent: float
    read_mb: float
    write_mb: float
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class NetworkMetrics:
    interface: str
    bytes_sent_mb: float
    bytes_recv_mb: float
    packets_sent: int
    packets_recv: int
    errors_in: int
    errors_out: int
    speed_mbps: Optional[int]
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())


@dataclass
class ProcessInfo:
    pid: int
    name: str
    status: str
    cpu_percent: float
    memory_mb: float
    memory_percent: float
    threads: int
    user: Optional[str]
    created: str


@dataclass
class SystemInfo:
    hostname: str
    os: str
    os_version: str
    architecture: str
    python_version: str
    boot_time: str
    uptime_hours: float


# ─── Collector ────────────────────────────────────────────────────────────────

class MetricsCollector:
    """Collects all system metrics via psutil."""

    def get_system_info(self) -> SystemInfo:
        boot = datetime.fromtimestamp(psutil.boot_time())
        uptime = (datetime.now() - boot).total_seconds() / 3600
        return SystemInfo(
            hostname=socket.gethostname(),
            os=platform.system(),
            os_version=platform.version(),
            architecture=platform.machine(),
            python_version=platform.python_version(),
            boot_time=boot.strftime("%Y-%m-%d %H:%M:%S"),
            uptime_hours=round(uptime, 2),
        )

    def get_cpu(self) -> CPUMetrics:
        freq = psutil.cpu_freq()
        stats = psutil.cpu_stats()

        # Temperature (Linux only, may not be available)
        temp = None
        try:
            temps = psutil.sensors_temperatures()
            if temps:
                for key in ('coretemp', 'cpu_thermal', 'k10temp', 'acpitz'):
                    if key in temps and temps[key]:
                        temp = temps[key][0].current
                        break
        except AttributeError:
            pass

        return CPUMetrics(
            percent=psutil.cpu_percent(interval=0.5),
            per_core=psutil.cpu_percent(interval=0.1, percpu=True),
            freq_mhz=round(freq.current, 1) if freq else None,
            temp_celsius=round(temp, 1) if temp else None,
            ctx_switches=stats.ctx_switches,
            interrupts=stats.interrupts,
        )

    def get_memory(self) -> MemoryMetrics:
        vm = psutil.virtual_memory()
        sw = psutil.swap_memory()
        gb = 1024 ** 3
        return MemoryMetrics(
            total_gb=round(vm.total / gb, 2),
            used_gb=round(vm.used / gb, 2),
            available_gb=round(vm.available / gb, 2),
            percent=vm.percent,
            swap_total_gb=round(sw.total / gb, 2),
            swap_used_gb=round(sw.used / gb, 2),
            swap_percent=sw.percent,
        )

    def get_disks(self) -> list[DiskMetrics]:
        results = []
        io = psutil.disk_io_counters(perdisk=True)
        mb = 1024 ** 2
        gb = 1024 ** 3

        for part in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(part.mountpoint)
            except PermissionError:
                continue

            # Match IO counters by device name
            dev_key = part.device.replace('/dev/', '').replace('\\', '').split(':')[0]
            disk_io = io.get(dev_key) or io.get(part.device, None)

            results.append(DiskMetrics(
                device=part.device,
                mountpoint=part.mountpoint,
                fstype=part.fstype,
                total_gb=round(usage.total / gb, 2),
                used_gb=round(usage.used / gb, 2),
                free_gb=round(usage.free / gb, 2),
                percent=usage.percent,
                read_mb=round(disk_io.read_bytes / mb, 2) if disk_io else 0.0,
                write_mb=round(disk_io.write_bytes / mb, 2) if disk_io else 0.0,
            ))
        return results

    def get_network(self) -> list[NetworkMetrics]:
        results = []
        counters = psutil.net_io_counters(pernic=True)
        stats = psutil.net_if_stats()
        mb = 1024 ** 2

        for iface, counter in counters.items():
            # Skip loopback and inactive
            st = stats.get(iface)
            if not st or not st.isup or iface.lower() == 'lo':
                continue
            results.append(NetworkMetrics(
                interface=iface,
                bytes_sent_mb=round(counter.bytes_sent / mb, 2),
                bytes_recv_mb=round(counter.bytes_recv / mb, 2),
                packets_sent=counter.packets_sent,
                packets_recv=counter.packets_recv,
                errors_in=counter.errin,
                errors_out=counter.errout,
                speed_mbps=st.speed if st.speed > 0 else None,
            ))
        return results

    def get_top_processes(self, n: int = 10) -> list[ProcessInfo]:
        procs = []
        for p in psutil.process_iter(['pid', 'name', 'status', 'cpu_percent',
                                       'memory_info', 'memory_percent',
                                       'num_threads', 'username', 'create_time']):
            try:
                info = p.info
                procs.append(ProcessInfo(
                    pid=info['pid'],
                    name=info['name'] or '—',
                    status=info['status'],
                    cpu_percent=round(info['cpu_percent'] or 0, 1),
                    memory_mb=round((info['memory_info'].rss if info['memory_info'] else 0) / 1024**2, 1),
                    memory_percent=round(info['memory_percent'] or 0, 1),
                    threads=info['num_threads'] or 0,
                    user=info['username'],
                    created=datetime.fromtimestamp(info['create_time']).strftime("%H:%M:%S")
                    if info['create_time'] else '—',
                ))
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue

        # Sort by CPU then RAM
        procs.sort(key=lambda p: (p.cpu_percent, p.memory_mb), reverse=True)
        return procs[:n]

    def snapshot(self) -> dict:
        """Full snapshot of all metrics."""
        return {
            "system":    self.get_system_info(),
            "cpu":       self.get_cpu(),
            "memory":    self.get_memory(),
            "disks":     self.get_disks(),
            "network":   self.get_network(),
            "processes": self.get_top_processes(),
            "timestamp": datetime.now().isoformat(),
        }
