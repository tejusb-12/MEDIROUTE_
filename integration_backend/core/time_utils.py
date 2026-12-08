"""
Shared time formatting helpers for converting PyMySQL TIME/timedelta values into
24-hour 'HH:MM' inputs (for Engine 2 DAA) and 12-hour 'HH:MM AM/PM' display strings.
"""

from __future__ import annotations

from typing import Any


def to_total_seconds(val: Any) -> int | None:
    """Extracts seconds since midnight from timedelta, time/datetime, int, or 'HH:MM' strings."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return int(val)
    if hasattr(val, "total_seconds"):
        return int(val.total_seconds())
    if hasattr(val, "seconds"):
        return int(val.seconds)
    if hasattr(val, "hour") and hasattr(val, "minute"):
        return val.hour * 3600 + val.minute * 60 + getattr(val, "second", 0)

    parts = str(val).strip().split(":")
    if len(parts) >= 2 and parts[0].isdigit() and parts[1].isdigit():
        return int(parts[0]) * 3600 + int(parts[1]) * 60
    return None


def format_time_hhmm(val: Any, fallback: str = "00:00") -> str:
    """Normalizes database time fields to 'HH:MM' 24-hour strings."""
    total_sec = to_total_seconds(val)
    if total_sec is None:
        s = str(val).strip() if val is not None else ""
        return s[:5] if len(s) >= 5 else fallback

    hours = (total_sec // 3600) % 24
    mins = (total_sec % 3600) // 60
    return f"{hours:02d}:{mins:02d}"


def format_time_12h(val: Any, fallback: str = "--") -> str:
    """Formats database time fields into 'HH:MM AM/PM' strings for UI display."""
    if val is None:
        return fallback
    if isinstance(val, str) and ("AM" in val or "PM" in val):
        return val

    total_sec = to_total_seconds(val)
    if total_sec is None:
        return str(val)

    hours = (total_sec // 3600) % 24
    mins = (total_sec % 3600) // 60
    period = "AM" if hours < 12 else "PM"
    display_h = hours % 12 or 12
    return f"{display_h:02d}:{mins:02d} {period}"
