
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

import csv
import json
import time
if __name__ == "__main__":
    level_2()

# ==========================================
# 10. TRANSIENT ERROR
# ==========================================

class TransientError(Exception):
    pass


# ==========================================
# 11. FLAKY CSV EXTRACTOR
# ==========================================

class FlakyCsvExtractor(CsvExtractor):

    def __init__(self, filepath):
        super().__init__(filepath)
        self.attempts = 0

    def extract(self):
        self.attempts += 1

        if self.attempts <= 2:
            raise TransientError(
                "network drive not available"
            )

        return super().extract()


# ==========================================
# 12. RETRYING EXTRACTOR
# ==========================================

class RetryingExtractor(Extractor):

    def __init__(self, inner):
        self.inner = inner

    def extract(self):

        for attempt in range(1, 5):

            try:
                return self.inner.extract()

            except TransientError as exc:

                if attempt == 4:
                    log.error("All retry attempts failed")
                    raise

                delay = 0.1 * (2 ** (attempt - 1))

                log.warning(
                    "Attempt %d failed (%s) - retrying in %.1f s",
                    attempt,
                    exc,
                    delay
                )

                time.sleep(delay)


# ==========================================
# 13. JSON LOADER
# ==========================================

class JsonLoader(Loader):

    def load(self, records):

        self.filepath.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            self.filepath,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                records,
                file,
                indent=4
            )

        self.rows_written = len(records)

        log.info(
            "Loaded %d records into JSON",
            self.rows_written
        )

        return self.rows_written


# ==========================================
# 14. RUN LEVEL 3
# ==========================================

def level_3():

    OUTDIR.mkdir(parents=True, exist_ok=True)

    flaky_extractor = FlakyCsvExtractor(PATH)

    extractor = RetryingExtractor(
        flaky_extractor
    )

    transformer = WeekTransformer()

    clean_loader = CsvLoader(
        OUTDIR / "orders_week3_clean.csv"
    )

    json_loader = JsonLoader(
        OUTDIR / "orders_week3_clean.json"
    )

    reject_loader = RejectLoader(
        OUTDIR / "rejected.csv"
    )

    pipeline = Pipeline(
        extractor=extractor,
        transformer=transformer,
        loaders=[clean_loader, json_loader],
        reject_loader=reject_loader
    )

    records = pipeline.run()

    print("=" * 55)
    print("  Level 3 - Retry + JSON Loader")
    print("=" * 55)

    print(
        f"  Total rows read : {flaky_extractor.rows_read}"
    )

    print(
        f"  Attempts        : {flaky_extractor.attempts}"
    )

    print(
        f"  Good rows       : {len(records)}"
    )

    print(
        f"  Rejected rows   : {len(transformer.rejected)}"
    )

    print()
    print("Output files:")
    print(f"  CSV  : {clean_loader.filepath}")
    print(f"  JSON : {json_loader.filepath}")
    print(f"  Rejects: {reject_loader.filepath}")

    print("=" * 55)


if __name__ == "__main__":
    level_3()
cat << 'EOF' > etl_classes.py
from abc import ABC, abstractmethod
import csv
import json
import time
from pathlib import Path

from robust_report import (
    parse_row,
    BadRecordError,
    PATH,
    OUTDIR,
    log,
    COLUMNS
)


# ============================================================
# 1. ABSTRACT EXTRACTOR
# ============================================================

class Extractor(ABC):

    @abstractmethod
    def extract(self):
        pass


# ============================================================
# 2. CSV EXTRACTOR
# ============================================================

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


# ============================================================
# 3. ABSTRACT TRANSFORMER
# ============================================================

class Transformer(ABC):

    def __init__(self):
        self.rejected = []

    @abstractmethod
    def transform(self, rows):
        pass


# ============================================================
# 4. WEEK TRANSFORMER
# ============================================================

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


# ============================================================
# 5. ABSTRACT LOADER
# ============================================================

class Loader(ABC):

    def __init__(self, filepath):
        self.filepath = Path(filepath)
        self.rows_written = 0

    @abstractmethod
    def load(self, records):
        pass


# ============================================================
# 6. CSV LOADER
# ============================================================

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


# ============================================================
# 7. REJECT LOADER
# ============================================================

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


# ============================================================
# 8. PIPELINE (COMPOSITION)
# ============================================================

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


# ============================================================
# 9. LEVEL 2 RUNNER
# ============================================================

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


# ============================================================
# 10. TRANSIENT ERROR
# ============================================================

class TransientError(Exception):
    """Raised when a temporary extraction error occurs."""
    pass


# ============================================================
# 11. FLAKY CSV EXTRACTOR
# ============================================================

class FlakyCsvExtractor(CsvExtractor):

    def __init__(self, filepath):
        super().__init__(filepath)
        self.attempts = 0

    def extract(self):
        self.attempts += 1

        if self.attempts <= 2:
            raise TransientError(
                "network drive not available"
            )

        return super().extract()


# ============================================================
# 12. RETRYING EXTRACTOR
# ============================================================

class RetryingExtractor(Extractor):

    def __init__(self, inner):
        self.inner = inner

    def extract(self):

        max_attempts = 4

        for attempt in range(1, max_attempts + 1):

            try:
                return self.inner.extract()

            except TransientError as exc:

                if attempt == max_attempts:
                    log.error("All retry attempts failed")
                    raise

                delay = 0.1 * (2 ** (attempt - 1))

                log.warning(
                    "Attempt %d failed (%s) - retrying in %.1f s",
                    attempt,
                    exc,
                    delay
                )

                time.sleep(delay)


# ============================================================
# 13. JSON LOADER
# ============================================================

class JsonLoader(Loader):

    def load(self, records):

        self.filepath.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        with open(
            self.filepath,
            "w",
            encoding="utf-8"
        ) as file:

            json.dump(
                records,
                file,
                indent=4
            )

        self.rows_written = len(records)

        log.info(
            "Loaded %d records into JSON",
            self.rows_written
        )

        return self.rows_written


# ============================================================
# 14. LEVEL 3 RUNNER
# ============================================================

def level_3():

    OUTDIR.mkdir(parents=True, exist_ok=True)

    # Extractor with retry functionality
    flaky_extractor = FlakyCsvExtractor(PATH)

    extractor = RetryingExtractor(
        flaky_extractor
    )

    # Transformer
    transformer = WeekTransformer()

    # Output loaders
    clean_loader = CsvLoader(
        OUTDIR / "orders_week3_clean.csv"
    )

    json_loader = JsonLoader(
        OUTDIR / "orders_week3_clean.json"
    )

    reject_loader = RejectLoader(
        OUTDIR / "rejected.csv"
    )

    # Pipeline
    pipeline = Pipeline(
        extractor=extractor,
        transformer=transformer,
        loaders=[
            clean_loader,
            json_loader
        ],
        reject_loader=reject_loader
    )

    records = pipeline.run()

    # Summary
    print("=" * 55)
    print("  Level 3 - Retry + JSON Loader")
    print("=" * 55)

    print(f"  Total rows read : {flaky_extractor.rows_read}")
    print(f"  Attempts        : {flaky_extractor.attempts}")
    print(f"  Good rows       : {len(records)}")
    print(f"  Rejected rows   : {len(transformer.rejected)}")

    print()
    print("Output files:")
    print(f"  CSV     : {clean_loader.filepath}")
    print(f"  JSON    : {json_loader.filepath}")
    print(f"  Rejects : {reject_loader.filepath}")

    print("=" * 55)


# ============================================================
# 15. MAIN ENTRY POINT
# ============================================================

if __name__ == "__main__":
    level_3()
EOF
python3 etl_classes.py
