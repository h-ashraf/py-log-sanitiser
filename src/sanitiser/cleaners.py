"""Deterministic normalisation helpers for strings, timestamps, and log fields."""

from __future__ import annotations

import re
from datetime import datetime, timezone

ACCEPTED_DATE_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%m-%d-%Y",
    "%d-%b-%Y",
)

ACCEPTED_TIMESTAMP_FORMATS: tuple[str, ...] = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%dT%H:%M:%S",
    "%Y-%m-%d %H:%M:%S.%f",
    "%Y/%m/%d %H:%M:%S",
)

_MULTISPACE_RE = re.compile(r"\s+")
_CONTROL_CHARS_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def clean_whitespace(value: str | None) -> str:
    """Strip control characters and leading/trailing whitespace, collapsing internal runs."""
    if value is None:
        return ""
    stripped_ctrl = _CONTROL_CHARS_RE.sub("", value)
    return _MULTISPACE_RE.sub(" ", stripped_ctrl.strip())


def normalise_email(value: str | None) -> str:
    """Clean whitespace and normalise email addresses to lowercase."""
    return clean_whitespace(value).lower()


def normalise_log_level(value: str | None) -> str:
    """Clean and uppercase a log severity level."""
    return clean_whitespace(value).upper()


def normalise_date(value: str | None) -> str:
    """Convert supported date strings into ISO-8601 format (YYYY-MM-DD).

    Raises:
        ValueError: If the date is empty or does not match an accepted format.
    """
    cleaned = clean_whitespace(value)
    if not cleaned:
        raise ValueError("Empty date value")

    for fmt in ACCEPTED_DATE_FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt)
            return parsed.strftime("%Y-%m-%d")
        except ValueError:
            continue

    raise ValueError(f"Unparseable or invalid date: '{cleaned}'")


def normalise_timestamp(value: str | None) -> str:
    """Convert supported log timestamps into ISO-8601 UTC format (YYYY-MM-DDTHH:MM:SSZ).

    Raises:
        ValueError: If the timestamp is empty or cannot be parsed.
    """
    cleaned = clean_whitespace(value)
    if not cleaned:
        raise ValueError("Empty timestamp value")

    # Handle trailing 'Z' explicitly if present
    iso_candidate = cleaned[:-1] + "+00:00" if cleaned.endswith("Z") else cleaned
    try:
        parsed_iso = datetime.fromisoformat(iso_candidate)
        if parsed_iso.tzinfo is not None:
            utc_dt = parsed_iso.astimezone(timezone.utc)
        else:
            utc_dt = parsed_iso.replace(tzinfo=timezone.utc)
        return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        pass

    for fmt in ACCEPTED_TIMESTAMP_FORMATS:
        try:
            parsed = datetime.strptime(cleaned, fmt).replace(tzinfo=timezone.utc)
            return parsed.strftime("%Y-%m-%dT%H:%M:%SZ")
        except ValueError:
            continue

    raise ValueError(f"Unparseable or invalid timestamp: '{cleaned}'")