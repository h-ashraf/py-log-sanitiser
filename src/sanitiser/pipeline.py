"""Streaming pipelines for sanitising and quarantining CSV and log files."""

from __future__ import annotations

import csv
import time
from dataclasses import dataclass
from pathlib import Path

from sanitiser.validators import (
    CLEAN_LOG_FIELDS,
    REQUIRED_CSV_FIELDS,
    validate_csv_row,
    validate_log_line,
)


@dataclass(frozen=True)
class PipelineStats:
    """Execution metrics produced by a sanitisation run."""

    total_rows: int
    clean_rows: int
    rejected_rows: int
    elapsed_seconds: float


def process_csv(
    input_path: Path,
    output_path: Path,
    rejected_path: Path,
    dry_run: bool = False,
) -> PipelineStats:
    """Stream a CSV file, writing clean records and quarantining invalid rows."""
    start_time = time.perf_counter()
    total = 0
    clean_count = 0
    rejected_count = 0

    if not dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        rejected_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig", newline="") as infile:
        reader = csv.DictReader(infile)
        if not reader.fieldnames:
            raise ValueError("Input CSV file is empty or missing headers.")

        rejected_headers = [*reader.fieldnames, "rejection_reason"]

        clean_file = output_path.open("w", encoding="utf-8", newline="") if not dry_run else None
        rej_file = rejected_path.open("w", encoding="utf-8", newline="") if not dry_run else None

        try:
            clean_writer = (
                csv.DictWriter(clean_file, fieldnames=list(REQUIRED_CSV_FIELDS))
                if clean_file
                else None
            )
            rej_writer = (
                csv.DictWriter(rej_file, fieldnames=rejected_headers, extrasaction="ignore")
                if rej_file
                else None
            )

            if clean_writer:
                clean_writer.writeheader()
            if rej_writer:
                rej_writer.writeheader()

            for row in reader:
                total += 1
                result = validate_csv_row(row)

                if result.is_valid:
                    clean_count += 1
                    if clean_writer:
                        clean_writer.writerow(result.cleaned_record)
                else:
                    rejected_count += 1
                    if rej_writer:
                        quarantined = {k: (v or "") for k, v in row.items() if k is not None}
                        quarantined["rejection_reason"] = result.reason
                        rej_writer.writerow(quarantined)
        finally:
            if clean_file:
                clean_file.close()
            if rej_file:
                rej_file.close()

    elapsed = time.perf_counter() - start_time
    return PipelineStats(
        total_rows=total,
        clean_rows=clean_count,
        rejected_rows=rejected_count,
        elapsed_seconds=elapsed,
    )


def process_logs(
    input_path: Path,
    output_path: Path,
    rejected_path: Path,
    dry_run: bool = False,
) -> PipelineStats:
    """Stream a line-delimited log file into clean structured CSV and a rejected log file."""
    start_time = time.perf_counter()
    total = 0
    clean_count = 0
    rejected_count = 0

    if not dry_run:
        output_path.parent.mkdir(parents=True, exist_ok=True)
        rejected_path.parent.mkdir(parents=True, exist_ok=True)

    with input_path.open("r", encoding="utf-8-sig") as infile:
        clean_file = output_path.open("w", encoding="utf-8", newline="") if not dry_run else None
        rej_file = rejected_path.open("w", encoding="utf-8") if not dry_run else None

        try:
            clean_writer = (
                csv.DictWriter(clean_file, fieldnames=list(CLEAN_LOG_FIELDS))
                if clean_file
                else None
            )
            if clean_writer:
                clean_writer.writeheader()

            for line in infile:
                total += 1
                result = validate_log_line(line)

                if result.is_valid:
                    clean_count += 1
                    if clean_writer:
                        clean_writer.writerow(result.cleaned_record)
                else:
                    rejected_count += 1
                    if rej_file:
                        raw_text = result.cleaned_record.get("raw_line", line.rstrip("\r\n"))
                        rej_file.write(f"{raw_text} | rejection_reason={result.reason}\n")
        finally:
            if clean_file:
                clean_file.close()
            if rej_file:
                rej_file.close()

    elapsed = time.perf_counter() - start_time
    return PipelineStats(
        total_rows=total,
        clean_rows=clean_count,
        rejected_rows=rejected_count,
        elapsed_seconds=elapsed,
    )