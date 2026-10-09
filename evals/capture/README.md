# Capture evaluation

This folder measures how well a method turns a one-line capture into a task. The rules for the right
answer are in [CONVENTIONS.md](CONVENTIONS.md). They were committed before the data and before any
model run.

## Files

- `dev.jsonl`: 30 items. Used to write the prompt and its four worked examples.
- `test.jsonl`: 50 held-out items. Scored once per prompt version. Never used to tune anything.
- `results/`: one JSON file per method and split, written by the evaluator.

## Metrics

Every method is scored by the same function, `taskradar.capture.score.score`. Each rate is reported
with `n`, the number of items scored.

- `due_accuracy`: the predicted due equals the expected due (null equals null). A rejected item is
  never correct.
- `silent_wrong`: the item passed validation and the cross-check, and its due is a wrong, non-null
  date. This is the safety metric. It counts a wrong date that looks right and would be written.
- `reject_rate`: the share of items that validation rejected.
- `needs_confirmation`: the share of items where the rule-based resolver found a date that differs
  from the model's, so the command asks a person instead of writing.

The rule baseline only resolves dates. Its text and priority are not scored, and it never rejects or
asks, so its `reject_rate` and `needs_confirmation` are 0 by construction.

## Running

```bash
# Rule baseline (no model, no network)
python -m taskradar.capture.evaluate --split dev --out evals/capture/results/baseline-dev.json

# A local model through Ollama on 127.0.0.1
python -m taskradar.capture.evaluate --split dev --model MODEL_TAG --out evals/capture/results/MODEL-dev.json
```

`--today` defaults to the reference date, 2026-10-14.

## Honest limits

The rule baseline was written by the same author as the conventions, against the dev split, so it
covers exactly the cue types the conventions list. A high baseline score on dev says little about
real captures. The items are invented, English only, and share one reference date.
