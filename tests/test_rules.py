from datetime import date

import pytest

from taskradar.capture.rules import resolve

WED = date(2026, 10, 14)


@pytest.mark.parametrize("capture, expected", [
    ("call the plumber tomorrow", "2026-10-15"),
    ("fix the tap today", "2026-10-14"),
    ("send it by Friday", "2026-10-16"),
    ("buy stamps on Wednesday", "2026-10-14"),
    ("ring them Monday", "2026-10-19"),
    ("renew the card next Monday", "2026-10-19"),
    ("check the alarms next Friday", "2026-10-23"),
    ("draft the newsletter next week", "2026-10-19"),
    ("tidy the shed this weekend", "2026-10-17"),
    ("order tyres in 3 days", "2026-10-17"),
    ("plan it in 2 weeks", "2026-10-28"),
    ("check it in a week", "2026-10-21"),
    ("return it in a fortnight", "2026-10-28"),
    ("pay the fees by end of month", "2026-10-31"),
    ("pay the bill by the end of the month", "2026-10-31"),
    ("email the venue end of next month", "2026-11-30"),
    ("submit the form 2026-10-22", "2026-10-22"),
    ("book a check-up on 30/10", "2026-10-30"),
    ("post the parcel by 20/10/2026", "2026-10-20"),
    ("finish the quilt by 5 November", "2026-11-05"),
    ("renew the registration by Oct 29", "2026-10-29"),
    ("order the uniform on 2 January", "2027-01-02"),
])
def test_cues(capture, expected):
    assert resolve(capture, WED) == date.fromisoformat(expected)


@pytest.mark.parametrize("capture", [
    "return the drill to Theo",
    "water the seedlings sometime soon",
    "cleaned the gutters yesterday",
    "met with the club last Tuesday",
    "submit the form 2026-10-01",
    "book the hall on 30/02/2027",
    "post it by 13/10/2026",
])
def test_no_date_or_past_or_impossible_is_none(capture):
    assert resolve(capture, WED) is None


def test_month_rollover():
    assert resolve("pay rent tomorrow", date(2026, 10, 31)) == date(2026, 11, 1)
    assert resolve("pay rent in 3 days", date(2026, 10, 30)) == date(2026, 11, 2)
    assert resolve("end of next month", date(2027, 1, 31)) == date(2027, 2, 28)


def test_year_rollover():
    late = date(2026, 12, 30)
    assert resolve("call Gran next Monday", late) == date(2027, 1, 4)
    assert resolve("send cards by 2 January", late) == date(2027, 1, 2)
    assert resolve("finish it by end of next month", late) == date(2027, 1, 31)
    assert resolve("book it on 3/1", late) == date(2027, 1, 3)


def test_weekday_on_sunday_and_next_on_sunday():
    sunday = date(2026, 10, 18)
    assert resolve("mow the lawn on Sunday", sunday) == sunday
    assert resolve("mow the lawn next Sunday", sunday) == date(2026, 10, 25)
