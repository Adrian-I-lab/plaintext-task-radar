"""Score a method on one eval split: python -m taskradar.capture.evaluate --split dev --out F."""

import argparse
import json
from datetime import date
from pathlib import Path

from . import llm
from .rules import resolve
from .score import score
from .validate import check


def iso(day: date | None) -> str | None:
    return day.isoformat() if day else None


def predict(capture: str, today: date, model: str | None, url: str) -> dict:
    if model is None:
        return {"predicted_due": iso(resolve(capture, today)), "status": "ok"}
    raw = llm.ask(capture, today, model, url)
    status, result, notes = check(capture, raw, today)
    return {"status": status, "predicted_due": iso(result["due"]) if result else None,
            "predicted_priority": result and result["priority"], "notes": notes, "raw": raw}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--split", choices=["dev", "test"], required=True)
    parser.add_argument("--model", help="Ollama model tag; omit it to score the rule baseline")
    parser.add_argument("--today", type=date.fromisoformat, default=date(2026, 10, 14))
    parser.add_argument("--data", type=Path, default=Path("evals/capture"))
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    url = llm.base_url() if args.model else ""
    lines = (args.data / f"{args.split}.jsonl").read_text(encoding="utf-8").splitlines()
    items = [{"id": row["id"], "expected_due": row["expected"]["due"],
              "expected_priority": row["expected"]["priority"],
              **predict(row["capture"], args.today, args.model, url)}
             for row in map(json.loads, filter(str.strip, lines))]
    result = {"method": args.model or "rules-baseline", "split": args.split,
              "today": args.today.isoformat(), **score(items)}
    if args.model:
        result["ollama_version"] = llm.call(url, "/api/version").get("version")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps({**result, "items": items}, indent=2, ensure_ascii=False) + "\n",
                        encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "counts"}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
