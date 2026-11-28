#!/usr/bin/env python3
"""লেভেল ২ — পরিষ্কার CSV লেখা আর পড়া।

চালানো: python3 week-04/to_csv.py
"""

import csv
import os

import item_report
import sales_tools


def main():
    records, totals, counts, cancelled = item_report.level_1()

    outdir = item_report.OUTDIR
    os.makedirs(outdir, exist_ok=True)
    clean = os.path.join(outdir, "sales_week2_clean.csv")
    summary = os.path.join(outdir, "item_summary.csv")

    columns = ["order_id", "order_date", "customer_name", "item_name",
               "quantity", "amount", "payment", "status"]

    with open(clean, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=columns)
        writer.writeheader()
        writer.writerows(records)

    with open(summary, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=["item_name", "orders", "total_amount"])
        writer.writeheader()
        for name in sorted(totals):
            writer.writerow({
                "item_name": name,
                "orders": counts[name],
                "total_amount": round(totals[name], 2),
            })

    print(f"লেখা হলো: {clean}  ({len(records)}টা সারি + হেডার)")
    print(f"লেখা হলো: {summary}  ({len(totals)}টা সারি + হেডার)")
    print()

    back = []
    with open(clean, newline="", encoding="utf-8") as fh:
        for rec in csv.DictReader(fh):
            rec["amount"] = float(rec["amount"])
            back.append(rec)

    total = 0.0
    for rec in back:
        total = total + rec["amount"]

    print(f"CSV থেকে ফেরত পড়লাম: {len(back)}টা record")
    print(f"সব মিলিয়ে: {sales_tools.taka(total)}")


if __name__ == "__main__":
    main()
