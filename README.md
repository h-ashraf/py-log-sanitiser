# CSV & Log Sanitiser CLI (`py-day1-log-sanitiser`)

A deterministic, zero-dependency Python command-line utility that ingests messy CSV exports or line-delimited application logs, normalises fields into canonical formats, routes valid records to clean output, and quarantines malformed entries with explicit audit reasons.

Built as **Day 1** of a 7-day Python software engineering sprint focused on clean CLI ergonomics, streaming I/O, defensive input validation, and automated testing.

---

## Key Features

- **Dual Ingestion Modes (`--format csv | log`):** Processes structured CSV datasets and unstructured server logs through a unified streaming pipeline.
- **Deterministic Normalisation:**
  - Strips ASCII control characters and redundant whitespace.
  - Canonicalises email addresses and service names to lowercase and log levels to uppercase (`WARNING` $\rightarrow$ `WARN`).
  - Coerces heterogeneous dates (`DD/MM/YYYY`, `MM-DD-YYYY`, `DD-Mon-YYYY`, `YYYY-MM-DD`) and timestamps into strict **ISO-8601** formats (`YYYY-MM-DD` and `YYYY-MM-DDTHH:MM:SSZ`).
- **Quarantine Audit Trail:** Invalid or structurally corrupted rows are never silently dropped—they are isolated into a dedicated rejected file annotated with a `rejection_reason`.
- **CI/CD-Ready Exit Codes & Dry-Run Mode:** Supports `--dry-run` for safe validation and `--strict` to return exit code `1` whenever quarantined records are detected.
- **Zero Runtime Dependencies:** Implemented purely with the Python 3.11+ Standard Library (`argparse`, `csv`, `pathlib`, `re`, `datetime`, `dataclasses`).

---

## Project Structure

```text
py-day1-log-sanitiser/
├── data/
│   ├── sample_messy.csv           # Sample CSV input containing whitespace, date, and schema anomalies
│   └── sample_app.log             # Sample application log containing malformed and invalid lines
├── src/
│   └── sanitiser/
│       ├── __init__.py
│       ├── cli.py                 # Argument parsing, exit code handling, and summary reporting
│       ├── cleaners.py            # Whitespace, email, date, and UTC timestamp normalisers
│       ├── validators.py          # Regex rules, structural checks, and ValidationResult model
│       └── pipeline.py            # Streaming readers/writers and quarantine routing
├── tests/
│   ├── __init__.py
│   ├── test_cleaners.py           # Unit tests for field normalisation helpers
│   ├── test_validators.py         # Unit tests for CSV and log validation edge cases
│   └── test_pipeline.py           # End-to-end integration tests using pytest tmp_path
├── .gitignore
├── pyproject.toml
└── README.md
```

---

## Quickstart

### 1. Clone & Set Up Virtual Environment

```bash
git clone https://github.com/<your-username>/py-day1-log-sanitiser.git
cd py-day1-log-sanitiser

python3 -m venv .venv
source .venv/bin/activate
pip install --upgrade pip pytest
```

### 2. Run Against Sample Fixtures

**Sanitise a messy CSV file:**
```bash
PYTHONPATH=src python3 -m sanitiser.cli \
  --format csv \
  --input data/sample_messy.csv \
  --output output/clean_users.csv \
  --rejected output/rejected_users.csv
```

**Sanitise an application log file:**
```bash
PYTHONPATH=src python3 -m sanitiser.cli \
  --format log \
  --input data/sample_app.log \
  --output output/clean_logs.csv \
  --rejected output/rejected_logs.log
```

**Preview validation results without writing files (`--dry-run`):**
```bash
PYTHONPATH=src python3 -m sanitiser.cli \
  --format csv \
  --input data/sample_messy.csv \
  --output output/clean_users.csv \
  --dry-run
```

---

## CLI Reference & Exit Codes

| Flag | Required | Default | Description |
| :--- | :---: | :--- | :--- |
| `-i, --input` | Yes | — | Path to raw input CSV or log file. |
| `-o, --output` | Yes | — | Destination path for sanitised output records. |
| `-r, --rejected` | No | `<input>_rejected.<ext>` | Destination path for quarantined invalid records. |
| `-f, --format` | No | `csv` | Input format mode (`csv` or `log`). |
| `--strict` | No | `False` | Exit with code `1` if one or more records are quarantined. |
| `--dry-run` | No | `False` | Validate records and print summary without writing output files. |

### Exit Codes

- `0`: Completed successfully (and zero rejections if `--strict` is enabled).
- `1`: Completed, but one or more records were quarantined while running in `--strict` mode.
- `2`: Input file missing, unreadable, empty, or invalid CLI arguments provided.

---

## Sample Output

```text
==================================================
CSV & Log Sanitiser — Execution Summary
==================================================
Input File      : data/sample_messy.csv
Format Mode     : CSV
Execution Mode  : WRITE
Total Processed : 9 records
Clean Written   : 4 records (44.44%)
Quarantined     : 5 records (55.56%)
Clean Output    : output/clean_users.csv
Rejected Output : output/rejected_users.csv
Elapsed Time    : 0.0012s
==================================================
```

---

## Running Tests

Execute the automated test suite with `pytest`:

```bash
pytest -v
```

---

## Engineering & Architecture Notes

1. **Streaming I/O over In-Memory DataFrames:** Rather than loading entire datasets into memory via `pandas`, `pipeline.py` iterates lazily over file handles (`csv.DictReader` and line iterators), keeping memory usage constant ($O(1)$) regardless of input file size.
2. **Pure Core Logic vs. Imperative Shell:** All normalisation (`cleaners.py`) and validation rules (`validators.py`) are implemented as pure functions returning immutable `@dataclass(frozen=True)` results, making edge cases fast to test in isolation without mocking filesystem I/O.
3. **Explicit Quarantine Routing:** Separating malformed records with a structured `rejection_reason` allows downstream ingestion pipelines to proceed safely while giving operators an actionable error log to inspect and replay.