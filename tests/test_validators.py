"""Unit tests for CSV row and log line validators."""

from __future__ import annotations

import pytest

from sanitiser.validators import validate_csv_row, validate_log_line


class TestValidateCsvRow:
    """Tests for validate_csv_row."""

    def test_valid_row_is_cleaned_and_accepted(self) -> None:
        raw = {
            "user_id": " 101 ",
            "full_name": "  Alice   Smith ",
            "email": " ALICE@EXAMPLE.COM ",
            "signup_date": " 14/03/2026 ",
        }
        result = validate_csv_row(raw)

        assert result.is_valid is True
        assert result.reason == ""
        assert result.cleaned_record == {
            "user_id": "101",
            "full_name": "Alice Smith",
            "email": "alice@example.com",
            "signup_date": "2026-03-14",
        }

    def test_extra_unescaped_columns_are_rejected(self) -> None:
        raw = {
            "user_id": "101",
            "full_name": "Alice Smith",
            "email": "alice@example.com",
            "signup_date": "2026-03-14",
            None: ["extra_col"],
        }
        result = validate_csv_row(raw)

        assert result.is_valid is False
        assert result.reason.startswith("MALFORMED_ROW")

    @pytest.mark.parametrize(
        ("field", "bad_val", "expected_prefix"),
        [
            ("user_id", "", "MISSING_REQUIRED_FIELD: user_id"),
            ("full_name", "   ", "MISSING_REQUIRED_FIELD: full_name"),
            ("user_id", "abc", "INVALID_USER_ID"),
            ("email", "not-an-email", "INVALID_EMAIL"),
            ("signup_date", "31/02/2026", "INVALID_DATE"),
        ],
    )
    def test_field_validation_failures(
        self, field: str, bad_val: str, expected_prefix: str
    ) -> None:
        row = {
            "user_id": "101",
            "full_name": "Alice Smith",
            "email": "alice@example.com",
            "signup_date": "2026-03-14",
        }
        row[field] = bad_val

        result = validate_csv_row(row)
        assert result.is_valid is False
        assert result.reason.startswith(expected_prefix)


class TestValidateLogLine:
    """Tests for validate_log_line."""

    def test_valid_log_line_normalises_warning_and_timestamp(self) -> None:
        line = "[2026-12-08T09:16:45Z]   WARNING   billing_worker:   Retry attempt 1  \n"
        result = validate_log_line(line)

        assert result.is_valid is True
        assert result.cleaned_record == {
            "timestamp": "2026-12-08T09:16:45Z",
            "level": "WARN",
            "service": "billing_worker",
            "message": "Retry attempt 1",
        }

    @pytest.mark.parametrize(
        ("raw_line", "expected_prefix"),
        [
            ("   \n", "EMPTY_LOG_LINE"),
            ("2026-12-08 09:21:00 INFO Missing brackets", "MALFORMED_LOG_FORMAT"),
            ("[2026-12-08 09:20:11] FATAL core_api: Crash", "INVALID_LOG_LEVEL"),
            ("[2026-99-99 25:61:00] ERROR auth_service: Bad clock", "INVALID_TIMESTAMP"),
        ],
    )
    def test_invalid_log_lines_are_quarantined_with_reason(
        self, raw_line: str, expected_prefix: str
    ) -> None:
        result = validate_log_line(raw_line)
        assert result.is_valid is False
        assert result.reason.startswith(expected_prefix)