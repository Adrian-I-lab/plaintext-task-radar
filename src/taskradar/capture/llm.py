"""Ask a model served by Ollama for a capture. Localhost only unless explicitly allowed."""

import json
import os
import urllib.parse
import urllib.request
from datetime import date

DEFAULT_URL = "http://127.0.0.1:11434"
LOCAL_HOSTS = {"127.0.0.1", "localhost", "::1"}
SCHEMA = {"type": "object", "additionalProperties": False, "required": ["text", "due", "priority"],
          "properties": {"text": {"type": "string"}, "due": {"type": ["string", "null"]},
                         "priority": {"enum": ["high", "medium", "low", None]}}}
# Four worked examples, copied verbatim from the dev split only (d01, d04, d11, d15).
EXAMPLES = [("send the draft to Mara by Friday", "Send the draft to Mara", "2026-10-16", None),
            ("urgent: fix the leaking tap today", "Fix the leaking tap", "2026-10-14", "high"),
            ("someday reorganise the garage", "Reorganise the garage", None, "low"),
            ("cleaned the gutters yesterday", "Cleaned the gutters", None, None)]
RULES = """Turn one line into a task. Reply with JSON only, with keys text, due, and priority.
Weeks start on Monday. Numeric dates are day first, so 14/10 is 14 October. "<weekday>" or "by
<weekday>" is the next such day on or after today. "next <weekday>" is that day in next week. "next
week" alone is next week's Monday. "this weekend" is this week's Saturday. "end of month" is this
month's last day. A date with no year is the next one on or after today. No clear date, a vague
date, a past date, or a past-tense line: due is null. urgent, asap, important: high. medium
priority: medium. when you can, someday, low priority: low. Otherwise priority is null. text keeps
the action and names, drops the date phrase and priority words, and starts with a capital letter."""


class RemoteRefused(ValueError):
    """The model URL is not on this machine and --allow-remote was not given."""


def base_url(allow_remote: bool = False) -> str:
    url = os.environ.get("TASKRADAR_OLLAMA_URL", DEFAULT_URL).rstrip("/")
    if urllib.parse.urlsplit(url).hostname not in LOCAL_HOSTS and not allow_remote:
        raise RemoteRefused(f"refusing remote model host {url} without --allow-remote")
    return url


def build_prompt(capture: str, today: date) -> str:
    shots = "\n".join(f"Input: {c}\nOutput: " + json.dumps({"text": t, "due": d, "priority": p})
                      for c, t, d, p in EXAMPLES)
    return (f"{RULES}\nToday is {today:%A %Y-%m-%d}. The examples use "
            f"Wednesday 2026-10-14.\n\n{shots}\nInput: {capture}\nOutput:")


def call(url: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    request = urllib.request.Request(url + path, data=data,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read())


def ask(capture: str, today: date, model: str, url: str) -> str:
    """The model's raw reply text. Validation happens elsewhere, never here."""
    body = {"model": model, "prompt": build_prompt(capture, today), "stream": False,
            "format": SCHEMA, "options": {"temperature": 0, "seed": 7}}
    return str(call(url, "/api/generate", body).get("response", ""))
