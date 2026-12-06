"""The date-range outlook the engine assembles from its own indications."""

from __future__ import annotations

import json
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "jyotish"))
import kundali_outlook as o  # noqa: E402
from kundali_outlook_text import render_outlook  # noqa: E402

BIRTH = "1997-08-17T23:10@Asia/Kolkata"


def _reading(
    status="traditional_indication", topics=("career",), refs=None, modifiers=()
):
    return {
        "screening": {
            "2027-01-21": {
                "status": status,
                "topics": list(topics),
                "reference_comparison": refs or {},
                "modifiers": list(modifiers),
            }
        }
    }


def test_runs_group_contiguous_dates_per_key():
    rows = [
        ("2027-01-01", ("a",)),
        ("2027-01-02", ("a",)),
        ("2027-01-04", ("a",)),
        ("2027-01-01", ("b",)),
    ]
    assert o._runs(rows) == [
        ("2027-01-01", "2027-01-01", ("b",)),
        ("2027-01-01", "2027-01-02", ("a",)),
        ("2027-01-04", "2027-01-04", ("a",)),
    ]


def test_status_needs_every_birth_time_to_qualify():
    day, topic = "2027-01-21", "career"
    assert o._status([_reading(), _reading()], day, topic) == "traditional_indication"
    assert (
        o._status([_reading(), _reading("no_call", ())], day, topic)
        == "birth_time_dependent"
    )
    assert o._status([_reading(), _reading("mixed")], day, topic) == "mixed"
    assert (
        o._status(
            [_reading(), _reading("competing_topics", ("career", "pay"))], day, topic
        )
        == "competing_topics"
    )
    assert (
        o._status([_reading("no_call", ()), _reading("no_call", ())], day, topic)
        is None
    )


def test_reference_windows_need_two_agreeing_references():
    readings = [
        _reading(
            refs={"lagna": {"career": {}}, "moon": {"career": {}}, "sun": {"pay": {}}}
        ),
        _reading(
            refs={"lagna": {"career": {}}, "moon": {"career": {}}, "sun": {"pay": {}}}
        ),
    ]
    windows, counts = o._references(readings, ["career", "pay"], date(2027, 1, 21), 1)
    assert windows == [
        {
            "topic": "career",
            "references": ["lagna", "moon"],
            "start": "2027-01-21",
            "end": "2027-01-21",
        }
    ]
    assert counts["career"] == {"lagna_days_all": 1, "lagna_days_any": 1}
    assert counts["pay"] == {"lagna_days_all": 0, "lagna_days_any": 0}


def test_shared_aspects_are_reported_only_when_all_birth_times_agree():
    snapshot = {
        "transits": {"Jupiter": {"sign": "Cancer"}, "Saturn": {"sign": "Aries"}},
        "periods": {"mahadasha": "Jupiter", "antardasha": "Saturn"},
    }
    natal = {"references": {"lagna": "Aries", "moon": "Capricorn", "sun": "Leo"}}
    both = [{"snapshots": {date(2027, 1, 21): snapshot}} for _ in range(2)]
    windows = o._shared_aspects(both, [natal, natal], date(2027, 1, 21), 1)
    assert [(w["sign"], w["houses"], w["both_period_lords"]) for w in windows] == [
        ("Capricorn", {"lagna": 10, "moon": 1, "sun": 6}, True)
    ]
    other = {
        "snapshots": {
            date(2027, 1, 21): {
                "transits": {
                    "Jupiter": {"sign": "Cancer"},
                    "Saturn": {"sign": "Pisces"},
                },
                "periods": {},
            }
        }
    }
    assert (
        o._shared_aspects([both[0], other], [natal, natal], date(2027, 1, 21), 1) == []
    )


def test_cli_turns_all_candidates_into_one_outlook():
    command = [
        sys.executable,
        str(ROOT / "jyotish/kundali_forecast.py"),
        "--outlook",
        "1997-08-17T23:00@Asia/Kolkata",
        "17.04899",
        "75.21771",
        "2027-01-21",
        "2027-01-22",
        "--times",
        "23:05,23:10",
        "--format",
        "json",
    ]
    result = subprocess.run(command, capture_output=True, text=True, timeout=120)
    assert result.returncode == 0, result.stdout + result.stderr
    report = json.loads(result.stdout)
    assert len(report["candidates"]) == 3 and report["days"] == 2
    assert [row["number"] for row in report["houses"]] == list(range(1, 12 + 1))
    assert all(set(row["lords"]) == set(o.LEVELS) for row in report["periods"])
    assert all(
        set(n["references"]) == {"lagna", "moon", "sun"}
        and set(n["varga_ascendants"]) == {"D4", "D9", "D10"}
        for n in report["natal"]
    )
    text = render_outlook(report)
    assert "Birth times checked" in text and "Monthly indications" in text
    assert (
        "Twelve houses" in text and "Reading from the ascendant, Moon and Sun" in text
    )
