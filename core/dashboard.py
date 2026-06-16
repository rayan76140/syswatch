#!/usr/bin/env python3
"""
SysWatch - Terminal Dashboard
Live terminal display using ANSI escape codes (no curses dependency).
"""

import os
import sys
import time
from datetime import datetime
from core.collector import MetricsCollector, CPUMetrics, MemoryMetrics


# ─── ANSI helpers ─────────────────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
RED    = "\033[31m"
GREEN  = "\033[32m"
YELLOW = "\033[33m"
BLUE   = "\033[34m"
CYAN   = "\033[36m"
WHITE  = "\033[37m"
BGNAVY = "\033[44m"
CLEAR  = "\033[2J\033[H"


def _color_pct(pct: float) -> str:
    if pct >= 90: return RED
    if pct >= 70: return YELLOW
    return GREEN


def _bar(pct: float, width: int = 20) -> str:
    pct = min(pct, 100)
    filled = int(pct / 100 * width)
    color  = _color_pct(pct)
    bar    = "█" * filled + "░" * (width - filled)
    return f"{color}[{bar}]{RESET} {pct:5.1f}%"


def _header(title: str, width: int = 70) -> str:
    pad = (width - len(title) - 2) // 2
    return f"{BGNAVY}{BOLD}{WHITE} {'─' * pad} {title} {'─' * pad} {RESET}"


# ─── Dashboard renderer ───────────────────────────────────────────────────────

class TerminalDashboard:
    def __init__(self, refresh: int = 2):
        self.refresh   = refresh
        self.collector = MetricsCollector()

    def _render(self):
        snap = self.collector.snapshot()
        sys_info = snap['system']
        cpu      = snap['cpu']
        mem      = snap['memory']
        disks    = snap['disks']
        nets     = snap['network']
        procs    = snap['processes']

        lines = [CLEAR]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # Title bar
        lines.append(f"{BOLD}{BLUE}╔══════════════════════════════════════════════╗{RESET}")
        lines.append(f"{BOLD}{BLUE}║        SysWatch — System Monitor             ║{RESET}")
        lines.append(f"{BOLD}{BLUE}╚══════════════════════════════════════════════╝{RESET}")
        lines.append(f"  Host: {CYAN}{sys_info.hostname}{RESET}   OS: {sys_info.os}   "
                     f"Uptime: {sys_info.uptime_hours}h   {WHITE}{now}{RESET}\n")

        # ── CPU ──────────────────────────────────────────────────────────────
        lines.append(_header("CPU"))
        lines.append(f"  Overall  {_bar(cpu.percent)}")
        for i, pct in enumerate(cpu.per_core[:8]):
            lines.append(f"  Core {i:<2}  {_bar(pct, 15)}")
        if cpu.freq_mhz:
            lines.append(f"  Freq: {CYAN}{cpu.freq_mhz} MHz{RESET}", )
        if cpu.temp_celsius:
            tc = _color_pct(cpu.temp_celsius / 80 * 100)
            lines.append(f"  Temp: {tc}{cpu.temp_celsius}°C{RESET}")

        # ── Memory ───────────────────────────────────────────────────────────
        lines.append("\n" + _header("MEMORY"))
        lines.append(f"  RAM   {_bar(mem.percent)}  "
                     f"({mem.used_gb}/{mem.total_gb} GB)")
        lines.append(f"  Swap  {_bar(mem.swap_percent)}  "
                     f"({mem.swap_used_gb}/{mem.swap_total_gb} GB)")

        # ── Disks ────────────────────────────────────────────────────────────
        lines.append("\n" + _header("DISKS"))
        for d in disks[:4]:
            lines.append(f"  {d.mountpoint:<12} {_bar(d.percent)}  "
                         f"{d.used_gb}/{d.total_gb} GB  [{d.fstype}]")

        # ── Network ──────────────────────────────────────────────────────────
        lines.append("\n" + _header("NETWORK"))
        lines.append(f"  {'Interface':<12} {'↓ Recv MB':>12} {'↑ Sent MB':>12} "
                     f"{'Err In':>8} {'Err Out':>8}")
        lines.append("  " + "─" * 60)
        for n in nets[:5]:
            lines.append(f"  {n.interface:<12} {n.bytes_recv_mb:>12.1f} {n.bytes_sent_mb:>12.1f} "
                         f"{n.errors_in:>8} {n.errors_out:>8}")

        # ── Top Processes ─────────────────────────────────────────────────────
        lines.append("\n" + _header("TOP PROCESSES"))
        lines.append(f"  {'PID':>6}  {'Name':<22} {'User':<12} {'CPU%':>6} {'RAM MB':>8} {'Thr':>4}")
        lines.append("  " + "─" * 64)
        for p in procs[:8]:
            cpu_c = _color_pct(p.cpu_percent)
            lines.append(
                f"  {p.pid:>6}  {p.name:<22} {(p.user or '—'):<12} "
                f"{cpu_c}{p.cpu_percent:>5.1f}%{RESET} {p.memory_mb:>8.1f} {p.threads:>4}"
            )

        lines.append(f"\n  {WHITE}Press Ctrl+C to quit  |  Refresh every {self.refresh}s{RESET}")
        print("\n".join(lines), flush=True)

    def run(self):
        print(f"{CYAN}[*] SysWatch starting... Press Ctrl+C to stop.{RESET}")
        try:
            while True:
                self._render()
                time.sleep(self.refresh)
        except KeyboardInterrupt:
            print(f"\n{YELLOW}[!] SysWatch stopped.{RESET}")


if __name__ == "__main__":
    TerminalDashboard(refresh=2).run()
