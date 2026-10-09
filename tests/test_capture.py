"""Capture layer tests. The HTTP layer is always mocked: no test talks to a live model."""

import io
import json
from datetime import date
from pathlib import Path

import pytest

from taskradar.capture import evaluate, llm
from taskradar.capture.validate import check, task_line, validate
from taskradar.cli import main

WED = date(2026, 10, 14)
EVALS = Path(__file__).resolve().parent.parent / "evals" / "capture"
NOTE = "---\ntitle: T\nstatus: active\npriority: low\n---\n\n## Tasks\n\n- [ ] old\n\n## Log\n\nx\n"


def reply(text="Send the draft to Mara", due="2026-10-16", priority=None, **extra):
    return json.dumps({"text": text, "due": due, "priority": priority, **extra})


@pytest.fixture
def ollama(monkeypatch):
    """Replace urllib's urlopen. Set .reply to the model's raw text; read .requests after."""
    class Fake:
        reply = reply()
        requests: list = []

        def __call__(self, request, timeout):
            body = json.loads(request.data) if request.data else None
            self.requests.append((request.full_url, body, timeout))
            payload = {"version": "0.0.0-test"} if body is None else {"response": self.reply}
            return io.BytesIO(json.dumps(payload).encode())

    fake = Fake()
    fake.requests = []
    monkeypatch.setattr(llm.urllib.request, "urlopen", fake)
    monkeypatch.delenv("TASKRADAR_OLLAMA_URL", raising=False)
    return fake


def test_valid_output_passes():
    result, reasons = validate(reply(priority="high"), WED)
    assert reasons == [] and result == {"text": "Send the draft to Mara",
                                        "due": date(2026, 10, 16), "priority": "high"}
    assert task_line(result) == "- [ ] Send the draft to Mara 📅 2026-10-16 ⏫"


@pytest.mark.parametrize("raw, reason", [
    ("not json at all", "output is not valid JSON"),
    ("[1, 2]", "output is not a JSON object"),
    (reply(extra="x"), "keys must be exactly text, due, and priority"),
    (json.dumps({"text": "a", "due": None}), "keys must be exactly text, due, and priority"),
    (reply(due="16/10/2026"), "due is not a YYYY-MM-DD date or null"),
    (reply(due="2026-02-30"), "due is not a YYYY-MM-DD date or null"),
    (reply(due="2026-10-13"), "due is before today or more than 366 days ahead"),
    (reply(due="2027-10-16"), "due is before today or more than 366 days ahead"),
    (reply(priority="critical"), "priority is not high, medium, low, or null"),
    (reply(text="  "), "text is empty or over 200 characters"),
    (reply(text="x" * 201), "text is empty or over 200 characters"),
    (reply(text="- [x] sneaky"), "text holds a task marker, a newline, or a date signifier"),
    (reply(text="two\nlines"), "text holds a task marker, a newline, or a date signifier"),
    (reply(text="a 📅 2026-10-20"), "text holds a task marker, a newline, or a date signifier"),
])
def test_every_rejection_reason(raw, reason):
    result, reasons = validate(raw, WED)
    assert result is None and reason in reasons


def test_cross_check_agreement_and_disagreement():
    assert check("send the draft to Mara by Friday", reply(), WED)[0] == "ok"
    status, _, notes = check("send the draft to Mara next Friday", reply(), WED)
    assert status == "needs_confirmation" and "2026-10-23" in notes[0]
    assert check("call Sam tomorrow", reply(due=None), WED)[0] == "needs_confirmation"
    assert check("think about shelves", reply(due=None), WED)[0] == "ok"


def test_request_shape_is_deterministic_and_local(ollama):
    llm.ask("send the draft by Friday", WED, "some-model", llm.base_url())
    url, body, timeout = ollama.requests[0]
    assert url == "http://127.0.0.1:11434/api/generate" and timeout == 60
    assert body["options"] == {"temperature": 0, "seed": 7} and body["stream"] is False
    assert body["format"]["required"] == ["text", "due", "priority"]
    assert "Today is Wednesday 2026-10-14" in body["prompt"]


def test_few_shot_examples_come_from_dev_only():
    dev = {r["capture"]: r["expected"] for r in map(json.loads, open(EVALS / "dev.jsonl"))}
    test = {json.loads(line)["capture"] for line in open(EVALS / "test.jsonl")}
    for capture, text, due, priority in llm.EXAMPLES:
        assert dev[capture] == {"text": text, "due": due, "priority": priority}
        assert capture not in test


@pytest.mark.parametrize("url", ["http://192.0.2.10:11434", "https://models.example.com"])
def test_remote_url_is_refused(ollama, monkeypatch, capsys, url):
    monkeypatch.setenv("TASKRADAR_OLLAMA_URL", url)
    assert main(["capture", "x by Friday", "--model", "m", "--today", "2026-10-14"]) == 2
    assert "without --allow-remote" in capsys.readouterr().err and ollama.requests == []
    assert llm.base_url(allow_remote=True) == url


def test_localhost_names_are_allowed(monkeypatch):
    for url in ("http://localhost:11434", "http://[::1]:11434"):
        monkeypatch.setenv("TASKRADAR_OLLAMA_URL", url)
        assert llm.base_url() == url


def capture(tmp_path, *extra):
    note = tmp_path / "note.md"
    note.write_text(NOTE)
    args = ["capture", "send the draft to Mara by Friday", "--model", "m",
            "--today", "2026-10-14", "--note", str(note), *extra]
    return main(args), note.read_text()


def test_print_only_without_write(ollama, tmp_path, capsys):
    code, text = capture(tmp_path)
    assert code == 0 and text == NOTE
    assert capsys.readouterr().out == "- [ ] Send the draft to Mara 📅 2026-10-16\n"


def test_write_appends_exactly_one_line_under_tasks(ollama, tmp_path):
    code, text = capture(tmp_path, "--write")
    assert code == 0
    added = "- [ ] Send the draft to Mara 📅 2026-10-16\n"
    assert text == NOTE.replace("- [ ] old\n", "- [ ] old\n" + added)


def test_rejected_output_writes_nothing(ollama, tmp_path, capsys):
    ollama.reply = reply(due="2026-10-01")
    code, text = capture(tmp_path, "--write")
    assert code == 3 and text == NOTE
    assert "rejected, nothing written" in capsys.readouterr().err


def test_disagreement_writes_nothing(ollama, tmp_path, capsys):
    ollama.reply = reply(due="2026-10-23")
    code, text = capture(tmp_path, "--write")
    assert code == 4 and text == NOTE
    assert "needs confirmation" in capsys.readouterr().err


def test_write_into_a_note_without_a_tasks_heading(ollama, tmp_path):
    note = tmp_path / "bare.md"
    note.write_text("# Bare\n")
    assert main(["capture", "send it by Friday", "--model", "m", "--today", "2026-10-14",
                 "--note", str(note), "--write"]) == 0
    assert note.read_text().endswith("\n## Tasks\n\n- [ ] Send the draft to Mara 📅 2026-10-16\n")


def test_model_is_required(monkeypatch, capsys):
    monkeypatch.delenv("TASKRADAR_MODEL", raising=False)
    assert main(["capture", "anything"]) == 2


def test_evaluate_with_mocked_model(ollama, tmp_path):
    out = tmp_path / "dev.json"
    assert evaluate.main(["--split", "dev", "--model", "m", "--out", str(out)]) == 0
    data = json.loads(out.read_text())
    assert data["n"] == 30 and data["ollama_version"] == "0.0.0-test"
    assert set(data["counts"]) == {"correct", "silent_wrong", "ok", "needs_confirmation",
                                   "rejected"}
    assert len(ollama.requests) == 31


def test_evaluate_baseline_never_calls_a_model(ollama, tmp_path):
    out = tmp_path / "dev.json"
    evaluate.main(["--split", "dev", "--out", str(out)])
    assert json.loads(out.read_text())["method"] == "rules-baseline" and ollama.requests == []
