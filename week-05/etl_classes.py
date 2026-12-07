
from abc import ABC, abstractmethod
import csv
from pathlib import Path

from robust_report import (
    parse_row,
    BadRecordError,
    PATH,
    OUTDIR,
    log,
    COLUMNS
)


# ==========================================
# 1. ABSTRACT EXTRACTOR
# ==========================================

class Extractor(ABC):

    @abstractmethod
    def extract(self):
        pass


# ==========================================
# 2. CSV EXTRACTOR
# ==========================================

class CsvExtractor(Extractor):

    def __init__(self, filepath):
        self.filepath = Path(filepath)
        self.rows_read = 0

    def extract(self):
        rows = []

        with open(
            self.filepath,
            "r",
            newline="",
            encoding="utf-8"
        ) as file:

            reader = csv.reader(file)
            next(reader)

            for line_no, row in enumerate(reader, start=2):
                rows.append((line_no, row))

        self.rows_read = len(rows)

        log.info("Extracted %d rows", self.rows_read)

        return rows


# ==========================================
# 3. ABSTRACT TRANSFORMER
# ==========================================

class Transformer(ABC):

    def __init__(self):
        self.rejected = []

    @abstractmethod
    def transform(self, rows):
        pass


# ==========================================
# 4. WEEK TRANSFORMER
# ==========================================

class WeekTransformer(Transformer):

    def __init__(self):
        super().__init__()
        self.seen_ids = set()

    def transform(self, rows):
        good_records = []

        for line_no, row in rows:

            try:
                record = parse_row(row, self.seen_ids)

            except BadRecordError as exc:

                self.rejected.append(
                    (line_no, type(exc).__name__, str(exc))
                )

                log.error(
                    "Line %d rejected: %s - %s",
                    line_no,
                    type(exc).__name__,
                    exc
                )

            else:
                self.seen_ids.add(record["order_id"])
                good_records.append(record)

        return good_records


# ==========================================
# 5. ABSTRACT LOADER
# ==========================================

class Loader(ABC):

    def __init__(self, filepath):
        self.filepath = Path(filepath)
        self.rows_written = 0

    @abstractmethod
    def load(self, records):
        pass


# ==========================================
# 6. CSV LOADER
# ==========================================

class CsvLoader(Loader):

    def load(self, records):

        self.filepath.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            self.filepath,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=COLUMNS
            )

            writer.writeheader()
            writer.writerows(records)

        self.rows_written = len(records)

        log.info(
            "Loaded %d clean records",
            self.rows_written
        )

        return self.rows_written


# ==========================================
# 7. REJECT LOADER
# ==========================================

class RejectLoader(Loader):

    def load(self, rejected):

        self.filepath.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            self.filepath,
            "w",
            newline="",
            encoding="utf-8"
        ) as file:

            writer = csv.writer(file)

            writer.writerow([
                "line_no",
                "error_type",
                "reason"
            ])

            writer.writerows(rejected)

        self.rows_written = len(rejected)

        log.info(
            "Loaded %d rejected records",
            self.rows_written
        )

        return self.rows_written


# ==========================================
# 8. PIPELINE (COMPOSITION)
# ==========================================

class Pipeline:

    def __init__(
        self,
        extractor,
        transformer,
        loaders,
        reject_loader
    ):
        self.extractor = extractor
        self.transformer = transformer
        self.loaders = loaders
        self.reject_loader = reject_loader

    def run(self):
        rows = self.extractor.extract()
        records = self.transformer.transform(rows)
        for loader in self.loaders:
            loader.load(records)
        self.reject_loader.load(self.transformer.rejected)
        return records


# ==========================================
# 9. RUN LEVEL 2
# ==========================================

def level_2():

    OUTDIR.mkdir(parents=True, exist_ok=True)

    extractor = CsvExtractor(PATH)
    transformer = WeekTransformer()

    clean_loader = CsvLoader(
        OUTDIR / "orders_week3_clean.csv"
    )

    reject_loader = RejectLoader(
        OUTDIR / "rejected.csv"
    )

    pipeline = Pipeline(
        extractor=extractor,
        transformer=transformer,
        loaders=[clean_loader],
        reject_loader=reject_loader
    )

    records = pipeline.run()

    total_rows = extractor.rows_read
    good_rows = len(records)
    rejected_rows = len(transformer.rejected)

    cancelled_rows = sum(
        1 for record in records
        if record["status"].strip().lower() == "cancelled"
    )

    sales_amount = sum(
        float(record["amount"])
        for record in records
        if record["status"].strip().lower() != "cancelled"
    )

    failure_rate = (
        rejected_rows / total_rows * 100
        if total_rows else 0
    )

    print("=" * 55)
    print("  Level 2 - ThelaGari week 3")
    print("=" * 55)

    print(f"  Total rows     : {total_rows}")
    print(
        f"  Good rows      : {good_rows} "
        f"(of which cancelled: {cancelled_rows})"
    )
    print(f"  Rejected rows  : {rejected_rows}")
    print(f"  Sales amount   : Tk {sales_amount:.2f}")

    print()
    print(f"  Failure rate   : {failure_rate:.1f}% (limit 5%)")

    if failure_rate > 5:
        print("  ABOVE LIMIT - check before publishing")

    print("=" * 55)

    print()
    print("Output files:")
    print(f"  Clean CSV    : {clean_loader.filepath}")
    print(f"  Rejected CSV : {reject_loader.filepath}")


if __name__ == "__main__":
    level_2()

