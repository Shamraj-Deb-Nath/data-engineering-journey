
#!/usr/bin/env python3
"""
Module 5 Assignment - Level 1
Robust CSV Pipeline with Exceptions and Logging
"""

import csv
import logging
from pathlib import Path
from datetime import date
from math import isfinite


# =========================
# FILE PATHS AND CONSTANTS
# =========================

BASE_DIR = Path(__file__).resolve().parent
PATH = BASE_DIR / "sales_week3_dirty.csv"
OUTDIR = BASE_DIR / "output"

COLUMNS = [
    "order_id", "order_date", "customer_name", "item_name",
    "quantity", "amount", "payment", "status"
]

PAYMENTS = {
    "bkash", "nagad", "rocket", "card", "cash on delivery"
}


# =========================
# CUSTOM EXCEPTIONS
# =========================

class BadRecordError(Exception):
    """Parent exception for invalid records."""


class MissingFieldError(BadRecordError):
    """Raised when a required field is missing."""


class BadValueError(BadRecordError):
    """Raised when a field contains an invalid value."""


class DuplicateOrderError(BadRecordError):
    """Raised when an order ID already exists."""


# =========================
# LOGGING SETUP
# =========================

def setup_logging():
    """Configure file and console logging."""

    OUTDIR.mkdir(parents=True, exist_ok=True)

    logger = logging.getLogger("module5")
    logger.setLevel(logging.DEBUG)
    logger.handlers.clear()
    logger.propagate = False

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(message)s"
    )

    # File handler: DEBUG and above
    file_handler = logging.FileHandler(
        OUTDIR / "pipeline.log",
        mode="w",
        encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(formatter)

    # Console handler: WARNING and above
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)
    console_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    return logger


log = setup_logging()


# =========================
# LEVEL 1 - ROW VALIDATION
# =========================

def parse_row(row, seen_ids):
    """
    Validate a CSV row.

    Returns:
        dict: Clean record.

    Raises:
        MissingFieldError
        BadValueError
        DuplicateOrderError
    """

    # 1. Exactly 8 columns
    if len(row) != 8:
        raise MissingFieldError(
            f"Expected 8 columns, got {len(row)}"
        )

    record = dict(zip(COLUMNS, [value.strip() for value in row]))

    # 2. Order ID cannot be empty
    if not record["order_id"]:
        raise MissingFieldError("order_id is empty")

    # 3. Customer name cannot be empty
    if not record["customer_name"]:
        raise MissingFieldError("customer_name is empty")

    # 4. Duplicate order ID
    if record["order_id"] in seen_ids:
        raise DuplicateOrderError(
            f"Duplicate order_id: {record['order_id']}"
        )

    # 5. Validate real YYYY-MM-DD date
    try:
        parsed_date = date.fromisoformat(record["order_date"])

        if parsed_date.isoformat() != record["order_date"]:
            raise ValueError("Date must use YYYY-MM-DD format")

    except ValueError as exc:
        raise BadValueError(
            f"Invalid order_date: {record['order_date']}"
        ) from exc

    # 6. Quantity must be a whole number above zero
    try:
        quantity = int(record["quantity"])

        if quantity <= 0:
            raise ValueError("Quantity must be above zero")

        record["quantity"] = quantity

    except ValueError as exc:
        raise BadValueError(
            f"Invalid quantity: {record['quantity']}"
        ) from exc

    # 7. Amount must be a valid number
    try:
        amount = float(record["amount"])

        if not isfinite(amount):
            raise ValueError("Amount must be finite")

        record["amount"] = amount

    except ValueError as exc:
        raise BadValueError(
            f"Invalid amount: {record['amount']}"
        ) from exc

    # 8. Validate payment method
    record["payment"] = record["payment"].lower()

    if record["payment"] not in PAYMENTS:
        raise BadValueError(
            f"Invalid payment method: {record['payment']}"
        )

    return record


# =========================
# LEVEL 1 - PIPELINE
# =========================

def level_1():

    # Read CSV
    with open(PATH, encoding="utf-8", newline="") as fh:
        reader = csv.reader(fh)
        next(reader)
        data_rows = list(reader)

    records = []
    rejected = []
    seen_ids = set()

    # Validate every row
    for line_no, row in enumerate(data_rows, start=2):

        try:
            rec = parse_row(row, seen_ids)

        except BadRecordError as exc:

            error_type = type(exc).__name__
            reason = str(exc)

            rejected.append((line_no, error_type, reason))

            log.error(
                "Line %d rejected: %s - %s",
                line_no,
                error_type,
                reason
            )

        else:
            records.append(rec)
            seen_ids.add(rec["order_id"])

            log.debug(
                "Line %d accepted: %s",
                line_no,
                rec["order_id"]
            )

    # Write rejected rows
    rejected_path = OUTDIR / "rejected.csv"

    with open(rejected_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)

        writer.writerow(["line_no", "error_type", "reason"])
        writer.writerows(rejected)

    # Calculate sales by payment method
    totals = {}

    for rec in records:

        if rec["status"].lower() == "cancelled":
            continue

        payment = rec["payment"]

        totals[payment] = (
            totals.get(payment, 0) + rec["amount"]
        )

    grand = round(sum(totals.values()), 2)

    # Summary
    total_rows = len(data_rows)
    good_rows = len(records)
    rejected_rows = len(rejected)

    cancelled = sum(
        1 for rec in records
        if rec["status"].lower() == "cancelled"
    )

    failure_rate = (
        rejected_rows / total_rows * 100
        if total_rows else 0
    )

    print("=" * 60)
    print("  Level 1 - ThelaGari week 3")
    print("=" * 60)

    print(f"  Total rows     : {total_rows}")
    print(f"  Good rows      : {good_rows} (of which cancelled: {cancelled})")
    print(f"  Rejected rows  : {rejected_rows}")
    print(f"  Sales amount   : Tk {grand:.2f}")

    print("\n  Sales by payment:")

    for payment, amount in sorted(totals.items()):
        print(f"    {payment:<20}: Tk {amount:.2f}")

    print("\n  Rejected rows:")

    for line_no, error_type, reason in rejected:
        print(f"    Line {line_no}: {error_type} - {reason}")

    print(f"\n  Failure rate   : {failure_rate:.1f}% (limit 5%)")

    if failure_rate > 5:
        print("  ABOVE LIMIT - check before publishing")
        log.warning(
            "Failure rate %.1f%% exceeds the 5%% limit",
            failure_rate
        )
    else:
        print("  Within acceptable limit")

    print("=" * 60)

    return grand


# =========================
# RUN PROGRAM
# =========================

if __name__ == "__main__":
    level_1()
