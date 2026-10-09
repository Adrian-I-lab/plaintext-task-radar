"""Rule-based due dates for the cues in evals/capture/CONVENTIONS.md: baseline and cross-check."""

import calendar
import re
from datetime import date, timedelta

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = {m.lower()[:3]: i for i, m in enumerate(calendar.month_name) if m}
MON = r"(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*"
DAY = "(" + "|".join(WEEKDAYS) + ")"
SPAN = {"day": 1, "week": 7, "fortnight": 14}


def day_month(today: date, day: int, month: int, year: int | None) -> date | None:
    """An explicit date. With no year, the next occurrence on or after today. Never in the past."""
    try:
        found = date(year or today.year, month, day)
        if year is None and found < today:
            found = date(today.year + 1, month, day)
    except ValueError:
        return None
    return found if found >= today else None


def resolve(capture: str, today: date) -> date | None:
    """The due date the conventions give for this capture, or None."""
    text = capture.lower()
    monday = today - timedelta(days=today.weekday())
    if re.search(r"\b(yesterday|last|ago)\b", text):
        return None
    if m := re.search(r"\b(\d{4})-(\d{2})-(\d{2})\b", text):
        return day_month(today, int(m[3]), int(m[2]), int(m[1]))
    if m := re.search(r"\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b", text):
        return day_month(today, int(m[1]), int(m[2]), int(m[3]) if m[3] else None)
    if m := re.search(rf"\b(\d{{1,2}}) {MON}\b", text):
        return day_month(today, int(m[1]), MONTHS[m[2]], None)
    if m := re.search(rf"\b{MON} (\d{{1,2}})\b", text):
        return day_month(today, int(m[2]), MONTHS[m[1]], None)
    if m := re.search(r"\bend of (next |the |this )?month\b", text):
        year, month = divmod(today.month + (m[1] == "next "), 12)
        return date(today.year + year, month + 1, 1) - timedelta(days=1)
    if m := re.search(rf"\bnext {DAY}\b", text):
        return monday + timedelta(days=7 + WEEKDAYS.index(m[1]))
    if re.search(r"\bnext week\b", text):
        return monday + timedelta(days=7)
    if "this weekend" in text:
        return monday + timedelta(days=5)
    if m := re.search(r"\bin (\d+|a) (day|week|fortnight)s?\b", text):
        return today + timedelta(days=(1 if m[1] == "a" else int(m[1])) * SPAN[m[2]])
    if m := re.search(r"\b(today|tomorrow)\b", text):
        return today + timedelta(days=int(m[1] == "tomorrow"))
    if m := re.search(rf"\b{DAY}\b", text):
        return today + timedelta(days=(WEEKDAYS.index(m[1]) - today.weekday()) % 7)
    return None
