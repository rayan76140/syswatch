# SysWatch — Python System Monitor

A real-time system monitoring tool built in pure Python.  
Monitors CPU, RAM, Disk, Network and Processes — with terminal dashboard, alert engine, and HTML/JSON report export.

---

## Features

- **Live terminal dashboard** — ANSI colored, auto-refresh every 2s
- **CPU monitoring** — overall usage, per-core, frequency, temperature
- **Memory monitoring** — RAM + swap usage
- **Disk monitoring** — usage per partition, read/write counters
- **Network monitoring** — bytes sent/received, packets, errors per interface
- **Top processes** — sorted by CPU + RAM usage
- **Alert engine** — configurable thresholds (CPU, RAM, disk, temperature)
- **HTML report** — styled report with progress bars and tables
- **JSON report** — machine-readable snapshot export

---

## Architecture

```
syswatch/
├── syswatch.py           # CLI entry point
├── requirements.txt
├── core/
│   ├── collector.py      # psutil metrics collector (dataclasses)
│   ├── alerts.py         # Alert engine with configurable thresholds
│   ├── dashboard.py      # ANSI terminal live dashboard
│   └── exporter.py       # HTML + JSON report export
├── reports/              # Generated reports (auto-created)
└── logs/                 # Log files (auto-created)
```

---

## Installation

```bash
pip install -r requirements.txt
```

Only **one** dependency: `psutil`

---

## Usage

```bash
# Live terminal dashboard (default)
python syswatch.py

# Custom refresh rate (5 seconds)
python syswatch.py --refresh 5

# One-shot snapshot in terminal
python syswatch.py --snapshot

# Export HTML report
python syswatch.py --report html

# Export JSON report
python syswatch.py --report json

# Export both formats
python syswatch.py --report both

# Custom thresholds
python syswatch.py --cpu-threshold 80 --mem-threshold 85 --disk-threshold 90
```

---

## Alert thresholds (defaults)

| Metric | Warning | Critical |
|--------|---------|----------|
| CPU usage | 85% | 95% |
| RAM usage | 90% | 95% |
| Disk usage | 90% | 95% |
| CPU temp | 80°C | 90°C |
| Swap usage | 70% | — |

---

## Skills demonstrated (BUT R&T)

- System administration concepts (CPU, RAM, disk, network interfaces)
- Python OOP with dataclasses
- Multi-metric collection via `psutil`
- ANSI terminal rendering (no external UI library)
- Alert engine with callback pattern
- HTML/JSON report generation
- CLI with `argparse`

---

## Requirements

- Python 3.10+
- `psutil >= 5.9.0`
- Linux / Windows / macOS

---

## Author

Rayan — BUT Réseaux & Télécommunications, IUT de Rouen
