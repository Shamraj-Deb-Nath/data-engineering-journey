#!/usr/bin/env python3
"""লেভেল ৩ — JSON রিপোর্ট।

চালানো: python3 week-04/to_json.py
"""

import json
import os

import item_report


def main():
    records, totals, counts, cancelled = item_report.level_1()

    outdir = item_report.OUTDIR
    os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "report_week2.json")

    date_totals, date_counts = item_report.totals_by(records, "order_date")
    by_item = {name: round(totals[name], 2) for name in sorted(totals)}
    by_date = {d: round(date_totals[d], 2) for d in sorted(date_totals)}

    best = max(totals, key=totals.get)
    dates = sorted(by_date)

    report = {
        "company": "ThelaGari",
        "week": f"{dates[0]} → {dates[-1]}",
        "counted": len(records),
        "cancelled": cancelled,
        "grand_total": round(sum(totals.values()), 2),
        "top_item": {
            "item_name": best,
            "orders": counts[best],
            "total_amount": round(totals[best], 2),
        },
        "by_item": by_item,
        "by_date": by_date,
    }

    with open(path, "w", encoding="utf-8") as fh:
        json.dump(report, fh, ensure_ascii=False, indent=2)

    print(f"লেখা হলো: {path}")

    with open(path, encoding="utf-8") as fh:
        back = json.load(fh)

    print(type(back["grand_total"]))
    print(back["top_item"]["item_name"])


if __name__ == "__main__":
    main()
