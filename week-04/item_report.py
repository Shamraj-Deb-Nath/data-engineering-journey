#!/usr/bin/env python3
import csv
import json
import os

import sales_tools

PATH = os.path.expanduser(
    "~/de-bootcamp/ostad-de-bootcamp/module-04/data/raw_sales_week2.txt"
)
OUTDIR = os.path.join("week-04", "output")


def parse_record(raw):
    parts = raw.split(";")
    return {
        "order_id":      sales_tools.clean_id(parts[0]),
        "order_date":    parts[1].strip(),
        "customer_name": sales_tools.clean_name(parts[2]),
        "item_name":     parts[3].strip(),
        "quantity":      int(parts[4].strip()),
        "amount":        sales_tools.clean_amount(parts[5]),
        "payment":       parts[6].strip().lower(),
        "status":        parts[7].strip().lower(),
    }


def totals_by(records, key):
    totals = {}
    counts = {}
    for rec in records:
        name = rec[key]
        totals[name] = totals.get(name, 0.0) + rec["amount"]
        counts[name] = counts.get(name, 0) + 1
    return totals, counts


# ========== লেভেল ১ ==========
def level_1():
    with open(PATH, encoding="utf-8") as fh:
        lines = fh.read().strip().split("\n")

    records = []
    cancelled = 0

    for raw in lines:
        rec = parse_record(raw)
        if sales_tools.is_cancelled(rec["status"]):
            cancelled += 1
            continue
        records.append(rec)

    print(f"মোট লাইন: {len(lines)}টা  ·  বাতিল: {cancelled}টা  ·  হিসাবে: {len(records)}টা")
    print()

    totals, counts = totals_by(records, "item_name")

    print("পণ্য ধরে হিসাব")
    for name in sorted(totals):
        print(f"   {name:<20} {counts[name]}টা   {sales_tools.taka(totals[name])}")

    print(f"   {'সব মিলিয়ে':<20} {len(records)}টা   {sales_tools.taka(sum(totals.values()))}")
    print()

    best = max(totals, key=totals.get)
    print(f"সবচেয়ে বেশি বিক্রি: {best} — {sales_tools.taka(totals[best])} ({counts[best]}টা অর্ডার)")
    print()

    return records, totals, counts



# ========== লেভেল ২ ==========
def level_2(records, totals, counts):
    os.makedirs(OUTDIR, exist_ok=True)
    clean = os.path.join(OUTDIR, "sales_week2_clean.csv")
    summary = os.path.join(OUTDIR, "item_summary.csv")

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

    print(f"CSV থেকে ফেরত পড়লাম: {len(back)}টা record")
    total = 0.0
    for rec in back:
        total = total + rec["amount"]
    print(f"সব মিলিয়ে: {sales_tools.taka(total)}")
    print()

    return back




# ========== লেভেল ৩ ==========
def level_3(records, totals, counts, cancelled):
    os.makedirs(OUTDIR, exist_ok=True)
    path = os.path.join(OUTDIR, "report_week2.json")

    by_date, date_counts = totals_by(records, "order_date")
    by_item = {name: round(totals[name], 2) for name in sorted(totals)}
    by_date = {d: round(by_date[d], 2) for d in sorted(by_date)}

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
    print()


def main():
    records, totals, counts = level_1()
    back = level_2(records, totals, counts)
    cancelled = 18 - len(records)
    level_3(records, totals, counts, cancelled)


if __name__ == "__main__":
    main()
