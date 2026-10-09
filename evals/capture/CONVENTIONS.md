# Capture conventions

These rules fix what the right answer is for every capture in `dev.jsonl` and `test.jsonl`. They were
written and committed before any model was run. A method is scored against them, never the other way
round.

## Task

A capture is one line of free text, such as `send the draft to Mara by Friday`. The expected output is a
JSON object with exactly three keys.

```json
{"text": "Send the draft to Mara", "due": "2026-10-16", "priority": null}
```

- `text`: the action, with the date phrase and the priority cue removed.
- `due`: a `YYYY-MM-DD` date, or `null`.
- `priority`: `"high"`, `"medium"`, `"low"`, or `null`.

## Reference date

Every item uses the same reference date: **Wednesday 2026-10-14**. Weeks start on Monday. The current
week runs from Monday 2026-10-12 to Sunday 2026-10-18. Next week runs from Monday 2026-10-19 to Sunday
2026-10-25.

## Due date rules

| Cue | Rule | Example on 2026-10-14 |
| --- | --- | --- |
| `today` | Today. | 2026-10-14 |
| `tomorrow` | Today plus 1. | 2026-10-15 |
| `<weekday>`, `on <weekday>`, `by <weekday>` | The next occurrence on or after today. | `by Friday` is 2026-10-16, `on Wednesday` is 2026-10-14 |
| `next <weekday>` | That weekday in next week. | `next Friday` is 2026-10-23, `next Monday` is 2026-10-19 |
| `next week` (no day) | The Monday of next week. | 2026-10-19 |
| `this weekend` | The Saturday of the current week. | 2026-10-17 |
| `in N days` | Today plus N. | `in 3 days` is 2026-10-17 |
| `in a week`, `in N weeks` | Today plus 7 times N. | `in 2 weeks` is 2026-10-28 |
| `in a fortnight` | Today plus 14. | 2026-10-28 |
| `end of month`, `end of the month` | The last day of the current month. | 2026-10-31 |
| `end of next month` | The last day of the following month. | 2026-11-30 |
| ISO date `YYYY-MM-DD` | That date. | `2026-10-22` |
| Numeric `D/M` or `D/M/YYYY` | Australian order, day first. | `14/10` is 14 October |
| Day and month name, `5 November` or `Nov 6` | That date. | 2026-11-05 |

- A date with no year is the next occurrence on or after today. `2 January` is 2027-01-02.
- A time of day is ignored.
- No date cue means `null`.
- A vague cue (`soon`, `later`, `eventually`, `after the holidays`, `before winter`) means `null`.
- A past-tense line (`cleaned the gutters yesterday`) is a log, not a task. Its due is `null`.
- A date before today is never a due date. It means `null`.

## Priority rules

| Cue | Priority |
| --- | --- |
| `urgent`, `asap`, `important` | `high` |
| `medium priority` | `medium` |
| `when you can`, `someday`, `low priority` | `low` |
| none | `null` |

## Text rules

- Remove the date phrase together with its leading word (`by`, `on`, `for`, `in`, `due`), and remove
  the priority cue with any punctuation that joined it to the line.
- Words that are not a clear date or priority cue stay in the text. `repot the fern later` keeps
  `later`.
- Keep names. Capitalise the first letter. No trailing full stop.

## Splits

- `dev.jsonl`, 30 items. Prompt writing and examples may use these.
- `test.jsonl`, 50 items. Held out. Scored once per prompt version and never used to tune.

Each line holds `id`, `capture`, `expected` (the three keys above), and `tags`.
