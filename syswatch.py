#!/usr/bin/env python3
"""
SysWatch — System Monitor
Usage:
  python syswatch.py                  # Live terminal dashboard
  python syswatch.py --snapshot       # One-shot snapshot in terminal
  python syswatch.py --report html    # Export HTML report
  python syswatch.py --report json    # Export JSON report
  python syswatch.py --report both    # Export both
  python syswatch.py --refresh 5      # Custom refresh rate (seconds)
"""

import argparse
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from core.collector import MetricsCollector
from core.alerts    import AlertEngine, Thresholds
from core.exporter  import export_html, export_json
from core.dashboard import TerminalDashboard


def print_snapshot(snapshot: dict, alerts: list):
    sys_i = snapshot['system']
    cpu   = snapshot['cpu']
    mem   = snapshot['memory']

    print(f"\n{'='*50}")
    print(f"  SysWatch Snapshot — {snapshot['timestamp']}")
    print(f"{'='*50}")
    print(f"  Host     : {sys_i.hostname}")
    print(f"  OS       : {sys_i.os} {sys_i.os_version[:30]}")
    print(f"  Uptime   : {sys_i.uptime_hours}h")
    print(f"  CPU      : {cpu.percent}%  ({len(cpu.per_core)} cores)")
    print(f"  RAM      : {mem.used_gb}/{mem.total_gb} GB  ({mem.percent}%)")

    print(f"\n  Disks:")
    for d in snapshot['disks']:
        print(f"    {d.mountpoint:<14} {d.used_gb}/{d.total_gb} GB  ({d.percent}%)")

    print(f"\n  Network:")
    for n in snapshot['network']:
        print(f"    {n.interface:<14} ↓{n.bytes_recv_mb} MB  ↑{n.bytes_sent_mb} MB")

    print(f"\n  Top 5 processes:")
    for p in snapshot['processes'][:5]:
        print(f"    [{p.pid:>6}] {p.name:<20} CPU:{p.cpu_percent}%  RAM:{p.memory_mb}MB")

    if alerts:
        print(f"\n  ⚠ Alerts ({len(alerts)}):")
        for a in alerts:
            print(f"    [{a.level}] {a.category}: {a.message}")
    else:
        print(f"\n  ✔ No alerts — all systems normal.")
    print()


def main():
    parser = argparse.ArgumentParser(
        description="SysWatch — Python System Monitor",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    parser.add_argument('--snapshot', action='store_true',
                        help='One-shot snapshot output in terminal')
    parser.add_argument('--report', choices=['html', 'json', 'both'],
                        help='Export a report file')
    parser.add_argument('--refresh', type=int, default=2,
                        help='Dashboard refresh rate in seconds (default: 2)')
    parser.add_argument('--cpu-threshold',    type=float, default=85.0)
    parser.add_argument('--mem-threshold',    type=float, default=90.0)
    parser.add_argument('--disk-threshold',   type=float, default=90.0)
    args = parser.parse_args()

    collector = MetricsCollector()
    thresholds = Thresholds(
        cpu_percent=args.cpu_threshold,
        memory_percent=args.mem_threshold,
        disk_percent=args.disk_threshold,
    )
    engine = AlertEngine(thresholds)

    # ── One-shot snapshot ────────────────────────────────────────────────────
    if args.snapshot or args.report:
        print("[*] Collecting metrics...")
        snapshot = collector.snapshot()
        alerts   = engine.evaluate(snapshot)

        if args.snapshot:
            print_snapshot(snapshot, alerts)

        if args.report in ('html', 'both'):
            export_html(snapshot, alerts)
        if args.report in ('json', 'both'):
            export_json(snapshot)
        return

    # ── Live dashboard ───────────────────────────────────────────────────────
    TerminalDashboard(refresh=args.refresh).run()


if __name__ == "__main__":
    main()
