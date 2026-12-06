#!/usr/bin/env python3
"""Compare frozen Jyotish screening and a baseline with a daily outcome log."""

import json
from datetime import date
from pathlib import Path
import sys


def _by_day(rows):
    result = {}
    for row in rows:
        day = date.fromisoformat(row["date"])
        if day in result:
            raise ValueError(f"duplicate date: {day}")
        topics = row["topics"]
        if not isinstance(topics, list) or not all(isinstance(topic, str) for topic in topics):
            raise ValueError(f"topics must be a list of strings for {day}")
        result[day] = set(topics)
    return result


def _score(observed, calls):
    dates = observed.keys()
    count = len(dates)
    called = sum(bool(calls[day]) for day in dates)
    event_days = sum(bool(observed[day]) for day in dates)
    hits = sum(bool(observed[day] & calls[day]) for day in dates)
    exact = sum(observed[day] == calls[day] and bool(calls[day]) for day in dates)
    true_topics = sum(len(observed[day] & calls[day]) for day in dates)
    called_topics = sum(len(calls[day]) for day in dates)
    event_topics = sum(len(observed[day]) for day in dates)
    return {
        "days": count, "called_days": called, "no_call_days": count - called,
        "event_days": event_days, "day_hits": hits, "exact_called_days": exact,
        "false_alarm_days": called - hits, "missed_event_days": event_days - hits,
        "coverage": called / count, "day_hit_rate": hits / called if called else None,
        "topic_precision": true_topics / called_topics if called_topics else None,
        "topic_recall": true_topics / event_topics if event_topics else None,
    }


def evaluate(forecast, observations, baseline):
    """Require explicit entries, including empty topic lists, on matched dates."""
    indications = forecast["indications"]
    actual = _by_day(observations)
    tested = _by_day(indications["screening"])
    comparison = _by_day(baseline)
    if not actual or actual.keys() != tested.keys() or actual.keys() != comparison.keys():
        raise ValueError("forecast, observed log and baseline must contain the same nonempty set of dates")
    allowed = set(indications["topics"])
    if any(topics - allowed for rows in (actual, tested, comparison) for topics in rows.values()):
        raise ValueError("topic not present in the frozen forecast")
    references = {
        name: _score(actual, {date.fromisoformat(row["date"]): set(row["reference_comparison"][name])
                             for row in indications["screening"]})
        for name in ("lagna", "moon", "sun") if all("reference_comparison" in row
                                                   for row in indications["screening"])
    }
    return {"rule_profile": indications["rule_profile"], "forecast": _score(actual, tested),
            "baseline": _score(actual, comparison), "reference_trigger_scores": references}


def main(argv):
    try:
        if len(argv) != 4:
            raise ValueError("usage: kundali_verify.py FORECAST_JSON OBSERVATIONS_JSON BASELINE_JSON")
        result = evaluate(*(json.loads(Path(path).read_text(encoding="utf-8")) for path in argv[1:]))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(json.dumps({"error": str(exc)}))
        return 2
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
