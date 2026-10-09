"""One scorer for every method, so the baseline and each model are measured the same way."""


def score(items: list[dict]) -> dict:
    """due_accuracy: predicted due equals expected (null equals null), never for a rejected item.
    silent_wrong: status ok with a wrong non-null due, a wrong date that looks right.
    reject_rate and needs_confirmation: the share of items with that status."""
    n = len(items)
    correct = sum(i["status"] != "rejected" and i["predicted_due"] == i["expected_due"]
                  for i in items)
    silent = sum(i["status"] == "ok" and i["predicted_due"] not in (None, i["expected_due"])
                 for i in items)
    counts = {s: sum(i["status"] == s for i in items) for s in ("ok", "needs_confirmation",
                                                                "rejected")}
    rates = {k: round(v / n, 4) if n else 0.0 for k, v in (
        ("due_accuracy", correct), ("silent_wrong", silent), ("reject_rate", counts["rejected"]),
        ("needs_confirmation", counts["needs_confirmation"]))}
    return {"n": n, **rates, "counts": {"correct": correct, "silent_wrong": silent, **counts}}
