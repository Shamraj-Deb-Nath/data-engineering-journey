# Week 06 — Config-driven reporting CLI

## 1. Run it from a fresh clone

```bash
git clone https://github.com/Shamraj-Deb-Nath/data-engineering-journey.git
cd data-engineering-journey
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp week-06/.env.example week-06/.env
python3 week-06/report.py --help
python3 week-06/report.py --source module-06/data/sales_week3.csv
```

Settings resolve in this order, last one wins:
`built-in defaults < config.yaml < REPORT_* environment < CLI flags`

Note: the outputs below were made with `week-05/sales_week3_dirty.csv`
(set in `config.yaml`), because the Module 6 data file was not yet on my machine.

## 2. Precedence proof

```text
$ python3 week-06/report.py --top 2
rank  item                    revenue
   1  Apel 1kg                7182.50
   2  Ilish 1kg               6000.00

$ REPORT_TOP=3 python3 week-06/report.py --log-level DEBUG
   DEBUG    top    = 3     from env
rank  item                    revenue
   1  Apel 1kg                7182.50
   2  Ilish 1kg               6000.00
   3  Miniket Chal 5kg        3101.25

$ REPORT_TOP=3 python3 week-06/report.py --top 2 --log-level DEBUG
   DEBUG    top    = 2     from flag
rank  item                    revenue
   1  Apel 1kg                7182.50
   2  Ilish 1kg               6000.00
```

## 3. `.env` is ignored

Screenshot of `git status` is attached with my submission in the class group.

## 4. What I nearly hard-coded

I nearly hard-coded the CSV path, because it was the only file I had.
What stopped me: the Module 6 file was missing, and with `--source` and
`config.yaml` I could build and test everything on the old file and switch
later by changing one line, without touching the code.
