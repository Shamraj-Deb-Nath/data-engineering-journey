# Module 5 - Robust ETL Pipeline

## Level 1
Implemented robust CSV parsing, validation, error handling, logging, and reporting.

## Level 2
Implemented an object-oriented ETL pipeline using abstract classes, inheritance, and composition.

## Level 3 - Bonus
Implemented a RetryingExtractor with exponential backoff and a JsonLoader for JSON output.

RetryingExtractor is-a Extractor through inheritance and has-a Extractor through composition. It can wrap different extractors, including a future ApiExtractor, without modifying the underlying extractor or the Pipeline.

## Results
- Total rows read: 30
- Good records: 22
- Rejected records: 8
- Successful extraction after 3 attempts.
- Output formats: CSV and JSON.
