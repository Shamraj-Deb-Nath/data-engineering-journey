#!/usr/bin/env python3
"""Module 6: a config-driven sales reporting CLI.

Settings resolve in this order, last one wins:
    built-in defaults < config.yaml < REPORT_* environment variables < CLI flags
"""
import argparse
import csv
import io
import json
import logging
import os
import sys
from datetime import datetime
from pathlib import Path

import yaml
from dotenv import load_dotenv

HERE = Path(__file__).resolve().parent
log = logging.getLogger("report")

# Layer 1: built-in defaults
DEFAULTS = {
    "source": "module-06/data/sales_week3.csv",
    "top": 5,
    "by": "revenue",
    "group": "item",
}
BY_CHOICES = ("revenue", "quantity")
GROUP_COLUMNS = {"item": "item_name", "customer": "customer_name", "payment": "payment"}
EXPECTED_FIELDS = 8


def parse_args(argv=None):
    p = argparse.ArgumentParser(
        description="Read a sales CSV and print a ranked table.",
        epilog="Settings resolve in this order, last one wins: "
               "built-in defaults < config.yaml < REPORT_* environment variables < flags. "
               "Example: python3 week-06/report.py --by quantity --top 3",
    )
    # No default= on the settings flags: None means "the user did not type it".
    p.add_argument("--source", metavar="PATH", help="CSV file to read")
    p.add_argument("--top", type=int, metavar="N", help="how many rows to show (default 5)")
    p.add_argument("--by", choices=BY_CHOICES, help="what to rank on (default revenue)")
    p.add_argument("--group", choices=list(GROUP_COLUMNS), help="what to group by (default item)")
    p.add_argument("--include-cancelled", action="store_true", help="count cancelled orders too")
    p.add_argument("--config", default=str(HERE / "config.yaml"), metavar="FILE",
                   help="config file (default week-06/config.yaml)")
    p.add_argument("--format", choices=("table", "json", "csv"), default="table",
                   help="how to print the result (default table)")
    p.add_argument("--out", metavar="FILE", help="write the result to FILE instead of the screen")
    p.add_argument("--log-level", choices=("DEBUG", "INFO", "WARNING", "ERROR"), default="WARNING",
                   help="how much to log (default WARNING)")
    return p.parse_args(argv)


def load_settings(args):
    settings, origin = {}, {}

    def apply(layer, name):
        for key, value in layer.items():
            if key in DEFAULTS and value is not None:
                settings[key] = value
                origin[key] = name

    # The order of these four lines IS the precedence rule.
    apply(DEFAULTS, "default")                                                  # 1. defaults
    apply(read_config(Path(args.config)), "config.yaml")                        # 2. config.yaml
    apply({k: os.environ.get("REPORT_" + k.upper()) for k in DEFAULTS}, "env")  # 3. environment
    apply({k: getattr(args, k) for k in DEFAULTS}, "flag")                      # 4. CLI flags

    # YAML and env give text: convert and check once, here, after merging.
    try:
        settings["top"] = int(settings["top"])
    except ValueError:
        raise ValueError(f"top must be a whole number, got {settings['top']!r} (from {origin['top']})")
    if settings["top"] < 1:
        raise ValueError(f"top must be 1 or more, got {settings['top']} (from {origin['top']})")
    if settings["by"] not in BY_CHOICES:
        raise ValueError(f"by must be one of {BY_CHOICES}, got {settings['by']!r} (from {origin['by']})")
    if settings["group"] not in GROUP_COLUMNS:
        raise ValueError(f"group must be one of {tuple(GROUP_COLUMNS)}, "
                         f"got {settings['group']!r} (from {origin['group']})")

    for key in DEFAULTS:
        log.debug("%-6s = %-40r from %s", key, settings[key], origin[key])
    return settings


def read_config(path):
    if not path.exists():
        log.debug("no config file at %s, skipping", path)
        return {}
    with path.open(encoding="utf-8") as f:
        data = yaml.safe_load(f) or {}   # safe_load, never load
    if not isinstance(data, dict):
        raise ValueError(f"{path} must hold 'key: value' lines")
    return data


def check_row(row):
    """Return why a row is broken, or None if it is fine."""
    if len(row) != EXPECTED_FIELDS:
        return f"expected {EXPECTED_FIELDS} fields, got {len(row)}"
    order_id, order_date, _customer, _item, quantity, amount, _payment, _status = (c.strip() for c in row)
    if not order_id:
        return "order_id is empty"
    try:
        datetime.strptime(order_date, "%Y-%m-%d")
    except ValueError:
        return f"bad date: {order_date!r}"
    try:
        qty = int(quantity)
    except ValueError:
        return f"quantity is not a number: {quantity!r}"
    if qty <= 0:
        return f"quantity is zero or negative: {qty}"
    try:
        float(amount)
    except ValueError:
        return f"amount is not a number: {amount!r}"
    return None


def build_report(settings, include_cancelled):
    column = GROUP_COLUMNS[settings["group"]]
    totals = {}
    stats = {"counted": 0, "dropped": 0, "cancelled": 0, "revenue": 0.0}

    with open(settings["source"], newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        header = [h.strip() for h in next(reader)]
        for row in reader:
            problem = check_row(row)
            if problem:
                log.error("line %d dropped — %s", reader.line_num, problem)
                stats["dropped"] += 1
                continue
            rec = dict(zip(header, (c.strip() for c in row)))
            # Readable is not the same as wanted: cancelled orders are not revenue.
            if rec["status"].lower() == "cancelled":
                stats["cancelled"] += 1
                if not include_cancelled:
                    continue
            stats["counted"] += 1
            amount = float(rec["amount"])
            stats["revenue"] += amount
            value = amount if settings["by"] == "revenue" else int(rec["quantity"])
            totals[rec[column]] = totals.get(rec[column], 0) + value

    ranked = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    return ranked[: settings["top"]], stats


def render(rows, settings, fmt):
    by, group = settings["by"], settings["group"]

    def show(v):
        return f"{v:.2f}" if by == "revenue" else str(v)

    if fmt == "json":
        data = [{"rank": i, group: name, by: round(v, 2)} for i, (name, v) in enumerate(rows, 1)]
        return json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, lineterminator="\n")
        w.writerow(["rank", group, by])
        for i, (name, v) in enumerate(rows, 1):
            w.writerow([i, name, show(v)])
        return buf.getvalue()

    val_w = max(len(by), 7)
    name_w = 31 - val_w
    lines = [f"rank  {group:<{name_w}}{by:>{val_w}}"]
    for i, (name, v) in enumerate(rows, 1):
        lines.append(f"{i:>4}  {name:<{name_w}}{show(v):>{val_w}}")
    return "\n".join(lines) + "\n"


def mask(key):
    return key[:7] + "..." + key[-4:]


def main(argv=None):
    args = parse_args(argv)
    logging.basicConfig(level=args.log_level, format="%(levelname)8s    %(message)s", stream=sys.stderr)

    load_dotenv(HERE / ".env")
    key = os.environ.get("THELAGARI_API_KEY")
    if key:
        print(f"API key: {mask(key)}", file=sys.stderr)
    else:
        log.warning("THELAGARI_API_KEY not set — copy week-06/.env.example to week-06/.env")

    try:
        settings = load_settings(args)
    except (ValueError, yaml.YAMLError) as e:
        log.error("bad settings: %s", e)
        return 2

    try:
        rows, stats = build_report(settings, args.include_cancelled)
    except FileNotFoundError:
        log.error("source file not found: %s", settings["source"])
        return 2

    text = render(rows, settings, args.format)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {len(rows)} rows to {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(text)
        sys.stdout.flush()

    # The human summary always goes to the screen (stderr), never into the data.
    print(f"\n{stats['counted']} rows counted · {stats['dropped']} dropped · "
          f"{stats['cancelled']} cancelled · total BDT {stats['revenue']:.2f}", file=sys.stderr)
    return 1 if stats["dropped"] else 0


if __name__ == "__main__":
    sys.exit(main())
