"""`taskradar capture`: print one validated task line, or append it to a note with --write."""

import os
import sys
from datetime import date
from pathlib import Path

from . import llm
from .validate import check, task_line


def add_parser(sub) -> None:
    cmd = sub.add_parser("capture", help="turn one line into a task with a local model")
    cmd.add_argument("line", help="the capture, in quotes")
    cmd.add_argument("--today", type=date.fromisoformat, metavar="YYYY-MM-DD")
    cmd.add_argument("--model", default=os.environ.get("TASKRADAR_MODEL"), help="Ollama model tag")
    cmd.add_argument("--note", type=Path, help="note to append to")
    cmd.add_argument("--write", action="store_true", help="append under '## Tasks' when valid")
    cmd.add_argument("--allow-remote", action="store_true", help="allow a model on another host")


def append_task(note: Path, line: str) -> None:
    lines = note.read_text(encoding="utf-8").splitlines()
    heads = [i for i, text in enumerate(lines) if text.strip() == "## Tasks"]
    if not heads:
        lines += ["", "## Tasks", "", line]
    else:
        end = next((i for i in range(heads[0] + 1, len(lines))
                    if lines[i].startswith(("# ", "## "))), len(lines))
        lines.insert(max(i for i in range(heads[0], end) if lines[i].strip()) + 1, line)
    note.write_text("\n".join(lines) + "\n", encoding="utf-8")


def fail(message: str, code: int) -> int:
    print(f"taskradar capture: {message}", file=sys.stderr)
    return code


def run(args) -> int:
    if not args.model:
        return fail("choose a model with --model or TASKRADAR_MODEL", 2)
    if args.write and not (args.note and args.note.is_file()):
        return fail("--write needs --note pointing at an existing note", 2)
    today = args.today or date.today()
    try:
        raw = llm.ask(args.line, today, args.model, llm.base_url(args.allow_remote))
    except llm.RemoteRefused as error:
        return fail(str(error), 2)
    except (OSError, ValueError) as error:
        return fail(f"no usable answer from the model ({error})", 5)
    status, result, notes = check(args.line, raw, today)
    if result is None:
        return fail("rejected, nothing written: " + "; ".join(notes), 3)
    print(task_line(result))
    if status == "needs_confirmation":
        return fail(f"needs confirmation, nothing written: {notes[0]}", 4)
    if args.write:
        append_task(args.note, task_line(result))
        print(f"appended to {args.note}")
    return 0
