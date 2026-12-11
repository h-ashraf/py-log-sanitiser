"""Command-line entrypoint for the CSV & Log Sanitiser."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from sanitiser.pipeline import PipelineStats, process_csv, process_logs


def build_parser() -> argparse.ArgumentParser:
    """Create and configure the argument parser."""
    parser = argparse.ArgumentParser(
        prog="sanitiser",
        description="Clean, normalise, and quarantine malformed CSV records or log lines.",
    )
    parser.add_argument(
        "-i",
        "--input",
        required=True,
        type=Path,
        help="Path to raw input CSV or log file.",
    )
    parser.add_argument(
        "-o",
        "--output",
        required=True,
        type=Path,
        help="Destination path for sanitised output.",
    )
    parser.add_argument(
        "-r",
        "--rejected",
        type=Path,
        default=None,
        help="Destination path for quarantined records (default: <input>_rejected.<ext>).",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=("csv", "log"),
        default="csv",
        help="Input format mode: 'csv' or 'log' (default: 'csv').",
    )
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Exit with status code 1 if any records are quarantined.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate input and print summary without writing output files.",
    )
    return parser


def resolve_rejected_path(input_path: Path, explicit_rejected: Path | None, fmt: str) -> Path:
    """Resolve the destination path for quarantined records."""
    if explicit_rejected is not None:
        return explicit_rejected
    suffix = ".csv" if fmt == "csv" else ".log"
    return input_path.with_name(f"{input_path.stem}_rejected{suffix}")


def main(argv: list[str] | None = None) -> int:
    """Run the CLI and return a POSIX exit code."""
    parser = build_parser()
    args = parser.parse_args(argv)

    input_path: Path = args.input
    if not input_path.is_file():
        print(f"Error: Input file not found: {input_path}", file=sys.stderr)
        return 2

    rejected_path = resolve_rejected_path(input_path, args.rejected, args.format)

    try:
        if args.format == "csv":
            stats: PipelineStats = process_csv(
                input_path=input_path,
                output_path=args.output,
                rejected_path=rejected_path,
                dry_run=args.dry_run,
            )
        else:
            stats = process_logs(
                input_path=input_path,
                output_path=args.output,
                rejected_path=rejected_path,
                dry_run=args.dry_run,
            )
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    clean_pct = (stats.clean_rows / stats.total_rows * 100) if stats.total_rows else 0.0
    rej_pct = (stats.rejected_rows / stats.total_rows * 100) if stats.total_rows else 0.0

    print("=" * 50)
    print("CSV & Log Sanitiser — Execution Summary")
    print("=" * 50)
    print(f"Input File      : {input_path}")
    print(f"Format Mode     : {args.format.upper()}")
    print(f"Execution Mode  : {'DRY-RUN' if args.dry_run else 'WRITE'}")
    print(f"Total Processed : {stats.total_rows:,} records")
    print(f"Clean Written   : {stats.clean_rows:,} records ({clean_pct:.2f}%)")
    print(f"Quarantined     : {stats.rejected_rows:,} records ({rej_pct:.2f}%)")
    if not args.dry_run:
        print(f"Clean Output    : {args.output}")
        print(f"Rejected Output : {rejected_path}")
    print(f"Elapsed Time    : {stats.elapsed_seconds:.4f}s")
    print("=" * 50)

    if args.strict and stats.rejected_rows > 0:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())