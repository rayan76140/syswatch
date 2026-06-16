#!/usr/bin/env python3
"""
SysWatch - Report Exporter
Exports snapshots to HTML and JSON formats.
"""

import json
import os
from dataclasses import asdict
from datetime import datetime


def _serial(obj):
    """JSON serializer for dataclasses."""
    if hasattr(obj, '__dataclass_fields__'):
        return asdict(obj)
    raise TypeError(f"Not serializable: {type(obj)}")


def export_json(snapshot: dict, output_dir: str = "reports") -> str:
    """Export snapshot to a JSON file."""
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(output_dir, f"report_{ts}.json")

    data = {k: (asdict(v) if hasattr(v, '__dataclass_fields__') else
                [asdict(i) for i in v] if isinstance(v, list) else v)
            for k, v in snapshot.items()}

    with open(path, 'w') as f:
        json.dump(data, f, indent=2, default=str)

    print(f"[+] JSON report saved: {path}")
    return path


def export_html(snapshot: dict, alerts: list, output_dir: str = "reports") -> str:
    """Export snapshot to a styled HTML report."""
    os.makedirs(output_dir, exist_ok=True)
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(output_dir, f"report_{ts}.html")

    sys   = snapshot['system']
    cpu   = snapshot['cpu']
    mem   = snapshot['memory']
    disks = snapshot['disks']
    nets  = snapshot['network']
    procs = snapshot['processes']

    def bar(pct, color="#2E75B6"):
        pct = min(pct, 100)
        clr = "#DC2626" if pct >= 90 else "#D97706" if pct >= 75 else color
        return (f'<div style="background:#e5e7eb;border-radius:4px;height:14px;width:100%">'
                f'<div style="background:{clr};width:{pct}%;height:100%;border-radius:4px"></div></div>'
                f'<small>{pct}%</small>')

    def alert_html():
        if not alerts:
            return '<p style="color:#16a34a">✔ No alerts — all systems normal.</p>'
        rows = ""
        for a in alerts:
            clr = "#dc2626" if a.level == "CRITICAL" else "#d97706"
            rows += (f'<tr><td style="color:{clr};font-weight:bold">{a.level}</td>'
                     f'<td>{a.category}</td><td>{a.message}</td></tr>')
        return f'<table class="tbl"><thead><tr><th>Level</th><th>Category</th><th>Message</th></tr></thead><tbody>{rows}</tbody></table>'

    disk_rows = ""
    for d in disks:
        disk_rows += (f"<tr><td>{d.device}</td><td>{d.mountpoint}</td><td>{d.fstype}</td>"
                      f"<td>{d.used_gb}/{d.total_gb} GB</td><td>{bar(d.percent)}</td></tr>")

    net_rows = ""
    for n in nets:
        net_rows += (f"<tr><td>{n.interface}</td><td>{n.bytes_recv_mb} MB</td>"
                     f"<td>{n.bytes_sent_mb} MB</td><td>{n.packets_recv}</td>"
                     f"<td>{n.packets_sent}</td><td>{n.errors_in}/{n.errors_out}</td></tr>")

    proc_rows = ""
    for p in procs:
        proc_rows += (f"<tr><td>{p.pid}</td><td>{p.name}</td><td>{p.user or '—'}</td>"
                      f"<td>{p.status}</td><td>{p.cpu_percent}%</td>"
                      f"<td>{p.memory_mb} MB</td><td>{p.threads}</td></tr>")

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<title>SysWatch Report — {sys.hostname}</title>
<style>
  *, *::before, *::after {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: Arial, sans-serif; background: #f4f7fa; color: #1a1a2e; font-size: 14px; }}
  header {{ background: #1F3864; color: #fff; padding: 20px 32px; }}
  header h1 {{ font-size: 22px; }} header p {{ font-size: 13px; opacity: .75; margin-top: 4px; }}
  .container {{ max-width: 1100px; margin: 0 auto; padding: 28px 20px; }}
  h2 {{ font-size: 16px; color: #1F3864; margin: 28px 0 12px; border-bottom: 2px solid #D5E8F0; padding-bottom: 6px; }}
  .cards {{ display: grid; grid-template-columns: repeat(auto-fit,minmax(180px,1fr)); gap: 14px; margin-bottom: 20px; }}
  .card {{ background: #fff; border-radius: 8px; padding: 18px 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); border-top: 4px solid #2E75B6; }}
  .card.red {{ border-color: #dc2626; }} .card.green {{ border-color: #16a34a; }} .card.yellow {{ border-color: #d97706; }}
  .card-val {{ font-size: 28px; font-weight: bold; }} .card-lbl {{ font-size: 11px; color: #6b7280; text-transform: uppercase; margin-top: 4px; }}
  .tbl {{ width: 100%; border-collapse: collapse; background: #fff; border-radius: 8px; box-shadow: 0 1px 4px rgba(0,0,0,.08); overflow: hidden; }}
  .tbl th {{ background: #1F3864; color: #fff; padding: 9px 12px; text-align: left; font-size: 12px; text-transform: uppercase; }}
  .tbl td {{ padding: 8px 12px; border-bottom: 1px solid #e5e7eb; }}
  .tbl tbody tr:last-child td {{ border-bottom: none; }}
  .tbl tbody tr:hover {{ background: #f0f7ff; }}
  .info-grid {{ display: grid; grid-template-columns: 1fr 1fr; gap: 8px 24px; background: #fff; border-radius: 8px; padding: 16px 20px; box-shadow: 0 1px 4px rgba(0,0,0,.08); }}
  .info-grid dt {{ color: #6b7280; font-size: 12px; }} .info-grid dd {{ font-weight: 600; margin-bottom: 8px; }}
  footer {{ text-align: center; color: #9ca3af; font-size: 12px; padding: 24px; }}
</style>
</head>
<body>
<header>
  <h1>SysWatch — System Report</h1>
  <p>Host: {sys.hostname} &nbsp;|&nbsp; Generated: {snapshot['timestamp']} &nbsp;|&nbsp; OS: {sys.os}</p>
</header>
<div class="container">

  <h2>System Information</h2>
  <dl class="info-grid">
    <dt>Hostname</dt><dd>{sys.hostname}</dd>
    <dt>OS</dt><dd>{sys.os}</dd>
    <dt>Architecture</dt><dd>{sys.architecture}</dd>
    <dt>Python</dt><dd>{sys.python_version}</dd>
    <dt>Boot Time</dt><dd>{sys.boot_time}</dd>
    <dt>Uptime</dt><dd>{sys.uptime_hours} hours</dd>
  </dl>

  <h2>Alerts</h2>
  {alert_html()}

  <h2>CPU</h2>
  <div class="cards">
    <div class="card {'red' if cpu.percent >= 85 else 'green'}">
      <div class="card-val">{cpu.percent}%</div><div class="card-lbl">CPU Usage</div>
    </div>
    <div class="card">
      <div class="card-val">{cpu.freq_mhz or '—'} MHz</div><div class="card-lbl">Frequency</div>
    </div>
    <div class="card {'red' if (cpu.temp_celsius or 0) >= 80 else 'green'}">
      <div class="card-val">{cpu.temp_celsius or '—'}°C</div><div class="card-lbl">Temperature</div>
    </div>
    <div class="card">
      <div class="card-val">{len(cpu.per_core)}</div><div class="card-lbl">Cores</div>
    </div>
  </div>

  <h2>Memory</h2>
  <div class="cards">
    <div class="card">
      <div class="card-val">{mem.used_gb} GB</div><div class="card-lbl">RAM Used / {mem.total_gb} GB</div>
    </div>
    <div class="card {'red' if mem.percent >= 90 else 'yellow' if mem.percent >= 75 else 'green'}">
      <div class="card-val">{mem.percent}%</div><div class="card-lbl">RAM Usage</div>
    </div>
    <div class="card">
      <div class="card-val">{mem.swap_used_gb} GB</div><div class="card-lbl">Swap Used / {mem.swap_total_gb} GB</div>
    </div>
    <div class="card">
      <div class="card-val">{mem.swap_percent}%</div><div class="card-lbl">Swap Usage</div>
    </div>
  </div>

  <h2>Disks</h2>
  <table class="tbl">
    <thead><tr><th>Device</th><th>Mount</th><th>FS</th><th>Used</th><th>Usage</th></tr></thead>
    <tbody>{disk_rows}</tbody>
  </table>

  <h2>Network Interfaces</h2>
  <table class="tbl">
    <thead><tr><th>Interface</th><th>Recv (MB)</th><th>Sent (MB)</th><th>Pkt Recv</th><th>Pkt Sent</th><th>Errors In/Out</th></tr></thead>
    <tbody>{net_rows}</tbody>
  </table>

  <h2>Top Processes</h2>
  <table class="tbl">
    <thead><tr><th>PID</th><th>Name</th><th>User</th><th>Status</th><th>CPU</th><th>RAM</th><th>Threads</th></tr></thead>
    <tbody>{proc_rows}</tbody>
  </table>

</div>
<footer>SysWatch &copy; {datetime.now().year} — Rayan, BUT R&T IUT de Rouen</footer>
</body>
</html>"""

    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)

    print(f"[+] HTML report saved: {path}")
    return path
