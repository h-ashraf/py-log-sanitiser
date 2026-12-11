"""Unit tests for string, date, and timestamp normalisation helpers."""

from __future__ import annotations

import pytest

from sanitiser.cleaners import (
    clean_whitespace,
    normalise_date,
    normalise_email,
    normalise_log_level,
    normalise_timestamp,
)


class TestCleanWhitespace:
    """Tests for clean_whitespace."""

    def test_strips_and_collapses_internal_whitespace(self) -> None:
        assert clean_whitespace("   Alice   Smith  ") == "Alice Smith"

    def test_removes_control_characters(self) -> None:
        assert clean_whitespace("hello\x00\x07\x1f world\x7f") == "hello world"

    def test_handles_none_and_empty_string(self) -> None:
        assert clean_whitespace(None) == ""
        assert clean_whitespace("   \t\n  ") == ""


class TestNormaliseEmail:
    """Tests for normalise_email."""

    def test_lowercases_and_trims_email(self) -> None:
        assert normalise_email("  USER@Example.COM  ") == "user@example.com"


class TestNormaliseLogLevel:
    """Tests for normalise_log_level."""

    def test_uppercases_and_trims_level(self) -> None:
        assert normalise_log_level("  error  ") == "ERROR"


class TestNormaliseDate:
    """Tests for normalise_date."""

    @pytest.mark.parametrize(
        ("raw_date", "expected_iso"),
        [
            ("2026-04-01", "2026-04-01"),
            (" 14/03/2026 ", "2026-03-14"),
            ("09-22-2026", "2026-09-22"),
            ("15-Aug-2026", "2026-08-15"),
        ],
    )
    def test_parses_supported_date_formats(self, raw_date: str, expected_iso: str) -> None:
        assert normalise_date(raw_date) == expected_iso

    @pytest.mark.parametrize("bad_date", ["", "   ", "31/02/2026", "2026-13-45", "not-a-date"])
    def test_rejects_invalid_or_impossible_dates(self, bad_date: str) -> None:
        with pytest.raises(ValueError):
            normalise_date(bad_date)


class TestNormaliseTimestamp:
    """Tests for normalise_timestamp."""

    @pytest.mark.parametrize(
        ("raw_ts", "expected_utc"),
        [
            ("2026-12-08 09:15:02", "2026-12-08T09:15:02Z"),
            ("2026-12-08T09:16:45Z", "2026-12-08T09:16:45Z"),
            ("2026/12/08 09:18:10", "2026-12-08T09:18:10Z"),
        ],
    )
    def test_normalises_timestamps_to_utc_iso(self, raw_ts: str, expected_utc: str) -> None:
        assert normalise_timestamp(raw_ts) == expected_utc

    @pytest.mark.parametrize("bad_ts", ["", "2026-99-99 25:61:00", "invalid timestamp"])
    def test_rejects_invalid_timestamps(self, bad_ts: str) -> None:
        with pytest.raises(ValueError):
            normalise_timestamp(bad_ts)