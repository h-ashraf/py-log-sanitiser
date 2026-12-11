"""End-to-end pipeline and CLI tests for CSV and log sanitisation."""

from __future__ import annotations

from pathlib import Path

from sanitiser.cli import main


def test_csv_pipeline_writes_clean_and_rejected_files(tmp_path: Path) -> None:
    raw_csv = tmp_path / "messy.csv"
    clean_csv = tmp_path / "clean.csv"
    rejected_csv = tmp_path / "rejected.csv"

    raw_csv.write_text(
        "user_id,full_name,email,signup_date\n"
        " 101 ,  Alice   Smith , ALICE@EXAMPLE.COM , 14/03/2026 \n"
        "102,Bad Date,bob@example.com,31/02/2026\n"
        "bad_id,Bad ID,charlie@example.com,2026-05-01\n",
        encoding="utf-8",
    )

    code = main(
        [
            "--format",
            "csv",
            "--input",
            str(raw_csv),
            "--output",
            str(clean_csv),
            "--rejected",
            str(rejected_csv),
        ]
    )

    assert code == 0
    assert clean_csv.read_text(encoding="utf-8").splitlines() == [
        "user_id,full_name,email,signup_date",
        "101,Alice Smith,alice@example.com,2026-03-14",
    ]

    rejected_content = rejected_csv.read_text(encoding="utf-8")
    assert "INVALID_DATE" in rejected_content
    assert "INVALID_USER_ID" in rejected_content


def test_log_pipeline_writes_structured_csv_and_rejected_log(tmp_path: Path) -> None:
    raw_log = tmp_path / "app.log"
    clean_csv = tmp_path / "clean_logs.csv"
    rejected_log = tmp_path / "rejected_logs.log"

    raw_log.write_text(
        "[2026-12-08 09:15:02] INFO auth_service: Login succeeded\n"
        "[2026-12-08 09:20:11] FATAL core_api: Unhandled error\n",
        encoding="utf-8",
    )

    code = main(
        [
            "--format",
            "log",
            "--input",
            str(raw_log),
            "--output",
            str(clean_csv),
            "--rejected",
            str(rejected_log),
        ]
    )

    assert code == 0
    assert clean_csv.read_text(encoding="utf-8").splitlines() == [
        "timestamp,level,service,message",
        "2026-12-08T09:15:02Z,INFO,auth_service,Login succeeded",
    ]
    assert "INVALID_LOG_LEVEL: 'FATAL'" in rejected_log.read_text(encoding="utf-8")


def test_dry_run_does_not_create_output_files(tmp_path: Path) -> None:
    raw_csv = tmp_path / "messy.csv"
    clean_csv = tmp_path / "clean.csv"
    rejected_csv = tmp_path / "rejected.csv"

    raw_csv.write_text(
        "user_id,full_name,email,signup_date\n"
        "101,Alice Smith,alice@example.com,2026-03-14\n",
        encoding="utf-8",
    )

    code = main(
        [
            "--input",
            str(raw_csv),
            "--output",
            str(clean_csv),
            "--rejected",
            str(rejected_csv),
            "--dry-run",
        ]
    )

    assert code == 0
    assert not clean_csv.exists()
    assert not rejected_csv.exists()


def test_strict_mode_exits_with_code_1_on_rejections(tmp_path: Path) -> None:
    raw_csv = tmp_path / "messy.csv"
    clean_csv = tmp_path / "clean.csv"

    raw_csv.write_text(
        "user_id,full_name,email,signup_date\n"
        "101,Alice Smith,not-an-email,2026-03-14\n",
        encoding="utf-8",
    )

    code = main(["--input", str(raw_csv), "--output", str(clean_csv), "--strict"])
    assert code == 1


def test_missing_input_exits_with_code_2(tmp_path: Path) -> None:
    code = main(["--input", str(tmp_path / "missing.csv"), "--output", str(tmp_path / "out.csv")])
    assert code == 2