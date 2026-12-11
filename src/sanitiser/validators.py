"""Validation rules for CSV records and line-delimited log entries."""

from __future__ import annotations

import re
from dataclasses import dataclass

from sanitiser.cleaners import (
    clean_whitespace,
    normalise_date,
    normalise_email,
    normalise_log_level,
    normalise_timestamp,
)

EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")
LOG_LINE_RE = re.compile(
    r"^\[(?P<timestamp>[^\]]+)\]\s+(?P<level>[A-Za-z]+)\s+(?P<service>[A-Za-z0-9_.-]+):\s+(?P<message>.+)$"
)
VALID_LOG_LEVELS: frozenset[str] = frozenset({"DEBUG", "INFO", "WARN", "WARNING", "ERROR", "CRITICAL"})
REQUIRED_CSV_FIELDS: tuple[str, ...] = ("user_id", "full_name", "email", "signup_date")
CLEAN_LOG_FIELDS: tuple[str, ...] = ("timestamp", "level", "service", "message")


@dataclass(frozen=True)
class ValidationResult:
    """Result of normalising and validating a single input record."""

    is_valid: bool
    cleaned_record: dict[str, str]
    reason: str = ""


def validate_csv_row(raw_row: dict[str | None, str | list[str] | None]) -> ValidationResult:
    """Normalise and validate a single row parsed from a CSV file."""
    if None in raw_row:
        return ValidationResult(False, {}, "MALFORMED_ROW: Extra unescaped columns detected")

    if any(raw_row.get(field) is None for field in REQUIRED_CSV_FIELDS):
        return ValidationResult(False, {}, "MALFORMED_ROW: Missing expected header columns")

    cleaned = {
        "user_id": clean_whitespace(str(raw_row["user_id"])),
        "full_name": clean_whitespace(str(raw_row["full_name"])),
        "email": normalise_email(str(raw_row["email"])),
        "signup_date": clean_whitespace(str(raw_row["signup_date"])),
    }

    for field in REQUIRED_CSV_FIELDS:
        if not cleaned[field]:
            return ValidationResult(False, cleaned, f"MISSING_REQUIRED_FIELD: {field}")

    if not cleaned["user_id"].isdigit():
        return ValidationResult(False, cleaned, f"INVALID_USER_ID: '{cleaned['user_id']}'")

    if not EMAIL_RE.match(cleaned["email"]):
        return ValidationResult(False, cleaned, f"INVALID_EMAIL: '{cleaned['email']}'")

    try:
        cleaned["signup_date"] = normalise_date(cleaned["signup_date"])
    except ValueError as exc:
        return ValidationResult(False, cleaned, f"INVALID_DATE: {exc}")

    return ValidationResult(True, cleaned)


def validate_log_line(raw_line: str) -> ValidationResult:
    """Parse, normalise, and validate a single log line.

    Expected format:
        [YYYY-MM-DD HH:MM:SS] LEVEL service_name: Message text
    """
    stripped_line = raw_line.rstrip("\r\n")
    if not clean_whitespace(stripped_line):
        return ValidationResult(False, {"raw_line": stripped_line}, "EMPTY_LOG_LINE")

    match = LOG_LINE_RE.match(clean_whitespace(stripped_line))
    if not match:
        return ValidationResult(
            False,
            {"raw_line": stripped_line},
            "MALFORMED_LOG_FORMAT: Expected '[timestamp] LEVEL service: message'",
        )

    level = normalise_log_level(match.group("level"))
    if level == "WARNING":
        level = "WARN"

    if level not in VALID_LOG_LEVELS:
        return ValidationResult(
            False,
            {"raw_line": stripped_line},
            f"INVALID_LOG_LEVEL: '{match.group('level')}'",
        )

    try:
        iso_timestamp = normalise_timestamp(match.group("timestamp"))
    except ValueError as exc:
        return ValidationResult(
            False,
            {"raw_line": stripped_line},
            f"INVALID_TIMESTAMP: {exc}",
        )

    service = clean_whitespace(match.group("service")).lower()
    message = clean_whitespace(match.group("message"))

    if not message:
        return ValidationResult(
            False,
            {"raw_line": stripped_line},
            "MISSING_REQUIRED_FIELD: message",
        )

    return ValidationResult(
        True,
        {
            "timestamp": iso_timestamp,
            "level": level,
            "service": service,
            "message": message,
        },
    )