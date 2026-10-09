"""Never trust model output: check it, then cross-check its date with the rules."""

import json
from datetime import date

from ..model import to_date
from .rules import resolve

KEYS = {"text", "due", "priority"}
SIGNS = {None: "", "high": " ⏫", "medium": " 🔼", "low": " 🔽"}


def validate(raw: str, today: date) -> tuple[dict | None, list[str]]:
    """Return (capture, []) when the output is acceptable, else (None, reasons)."""
    try:
        data = json.loads(raw)
    except (TypeError, ValueError):
        return None, ["output is not valid JSON"]
    if not isinstance(data, dict):
        return None, ["output is not a JSON object"]
    reasons = [] if set(data) == KEYS else ["keys must be exactly text, due, and priority"]
    text, due = data.get("text"), data.get("due")
    parsed = to_date(due) if isinstance(due, str) else None
    if due is not None and parsed is None:
        reasons.append("due is not a YYYY-MM-DD date or null")
    elif parsed and not 0 <= (parsed - today).days <= 366:
        reasons.append("due is before today or more than 366 days ahead")
    if data.get("priority") not in SIGNS:
        reasons.append("priority is not high, medium, low, or null")
    if not isinstance(text, str) or not text.strip() or len(text) > 200:
        reasons.append("text is empty or over 200 characters")
    elif any(s in text for s in ("[", "]", "\n", "\r", "📅", "✅", "due:")):
        reasons.append("text holds a task marker, a newline, or a date signifier")
    if reasons:
        return None, reasons
    return {"text": text.strip(), "due": parsed, "priority": data["priority"]}, []


def check(capture: str, raw: str, today: date) -> tuple[str, dict | None, list[str]]:
    """(status, capture, notes). Status is ok, rejected, or needs_confirmation when the
    rules find a date that differs from the model's, including a date the model missed."""
    result, reasons = validate(raw, today)
    if result is None:
        return "rejected", None, reasons
    rule = resolve(capture, today)
    if rule is not None and rule != result["due"]:
        return "needs_confirmation", result, [f"model says {result['due']}, rules say {rule}"]
    return "ok", result, []


def task_line(result: dict) -> str:
    due = f" 📅 {result['due']}" if result["due"] else ""
    return f"- [ ] {result['text']}{due}{SIGNS[result['priority']]}"
