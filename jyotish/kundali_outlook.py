"""A date-range outlook assembled from the engine's own traditional indications.

Every candidate birth time is read with all four Vimshottari levels, all
twelve houses and the ascendant, Moon and Sun references. Agreement across
candidate times is reported as a status; no event outcome is inferred.
"""

from __future__ import annotations

from collections import defaultdict
from datetime import date, timedelta
from itertools import groupby

import astronomy
import kundali_engine
import kundali_forecast
from kundali_indications import LEVELS
from kundali_transit_overlap import shared_aspects

CHUNK_DAYS = 60
REFERENCES = ("lagna", "moon", "sun")
VARGA_CODES = ("D4", "D9", "D10")


def _runs(rows: list[tuple[str, tuple]]) -> list[tuple[str, str, tuple]]:
    """Group dates sharing a key into maximal contiguous runs."""
    grouped = defaultdict(set)
    for day, key in rows:
        grouped[key].add(day)
    runs = []
    for key, days in grouped.items():
        chunk = []
        for day in sorted(days):
            if chunk and date.fromisoformat(day) - date.fromisoformat(
                chunk[-1]
            ) == timedelta(days=1):
                chunk.append(day)
            else:
                if chunk:
                    runs.append((chunk[0], chunk[-1], key))
                chunk = [day]
        if chunk:
            runs.append((chunk[0], chunk[-1], key))
    return sorted(runs, key=lambda run: (run[0], run[1]))


def _dates(first: str, last: str):
    day = date.fromisoformat(first)
    end = date.fromisoformat(last)
    while day <= end:
        yield day.isoformat()
        day += timedelta(days=1)


def _natal(birth: str, lat: float, lon: float) -> dict:
    stamp = kundali_engine.utc_instant(birth)
    if not stamp:
        raise ValueError(f"missing birth date and time: {birth!r}")
    chart = astronomy.compute_full_chart_v2(stamp, lat, lon)
    planets = {p["name"]: p["sidereal_longitude"] for p in chart["planets"]}
    sign = lambda longitude: astronomy.SIGNS[int(longitude // 30) % 12]
    return {
        "birth": birth,
        "references": {
            "lagna": sign(chart["ascendant"]),
            "moon": sign(planets["Moon"]),
            "sun": sign(planets["Sun"]),
        },
        "varga_ascendants": {
            code: sign(astronomy.varga_longitude(chart["ascendant"], code))
            for code in VARGA_CODES
        },
    }


def _read(birth: str, lat: float, lon: float, start: date, end: date) -> dict:
    """One candidate's indications over the range, indexed by date."""
    reading = {}
    cursor = start
    while cursor <= end:
        count = min(CHUNK_DAYS, (end - cursor).days + 1)
        out = kundali_forecast.forecast(
            birth, lat, lon, cursor, count, indications=True
        )
        if out.get("error"):
            raise ValueError(out["error"])
        part = out["indications"]
        reading.setdefault("timezone", part["timezone"])
        reading.setdefault("houses", part["houses"])
        for row in part["screening"]:
            reading.setdefault("screening", {})[row["date"]] = row
        for snapshot in part["days"]:
            reading.setdefault("snapshots", {})[
                date.fromisoformat(snapshot["at"][:10])
            ] = snapshot
        for name, topic in part["topics"].items():
            table = reading.setdefault("topics", {}).setdefault(name, {})
            for window in topic["windows"]:
                for sample in window["samples"]:
                    table.setdefault(sample["at"][:10], sample)
        for house in part["houses"]:
            table = reading.setdefault("house_days", {}).setdefault(house["number"], {})
            for window in house["windows"]:
                for sample in window["samples"]:
                    table.setdefault(sample["at"][:10], sample)
        cursor += timedelta(days=count)
    return reading


def _periods(readings: list[dict], start: date, days: int) -> list[dict]:
    rows = []
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        lords = []
        for level in LEVELS:
            values = {
                r["snapshots"][date.fromisoformat(day)]["periods"][level]
                for r in readings
                if date.fromisoformat(day) in r["snapshots"]
            }
            lords.append(values.pop() if len(values) == 1 else None)
        rows.append((day, tuple(lords)))
    return [
        {"start": first, "end": last, "lords": dict(zip(LEVELS, lords))}
        for first, last, lords in _runs(rows)
    ]


def _status(readings: list[dict], day: str, topic: str) -> str | None:
    values = []
    for reading in readings:
        screen = reading["screening"].get(day, {})
        values.append(
            screen["status"] if topic in screen.get("topics", []) else "no_call"
        )
    if all(value == "no_call" for value in values):
        return None
    if any(value == "no_call" for value in values):
        return "birth_time_dependent"
    if "competing_topics" in values:
        return "competing_topics"
    if "mixed" in values:
        return "mixed"
    return "traditional_indication"


def _window_topics(readings: list[dict], day: str, topic: str, status: str) -> tuple:
    if status == "competing_topics":
        for reading in readings:
            screen = reading["screening"].get(day, {})
            if screen.get("status") == "competing_topics":
                return tuple(sorted(screen["topics"]))
    return (topic,)


def _contacts(readings: list[dict], first: str, last: str, topics: tuple) -> list[dict]:
    out = []
    for day in _dates(first, last):
        hits = []
        for reading in readings:
            for topic in topics:
                sample = reading["topics"].get(topic, {}).get(day)
                if sample:
                    hits.extend(sample["contacts"])
        if hits:
            best = min(hits, key=lambda hit: hit["orb"])
            out.append(
                {
                    "date": day,
                    "planet": best["planet"],
                    "natal_planet": best["natal_planet"],
                    "orb_max": round(max(hit["orb"] for hit in hits), 2),
                }
            )
    return out


def _windows(
    readings: list[dict], start: date, days: int, topics: list[str]
) -> list[dict]:
    rows, seen = [], set()
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        for topic in topics:
            status = _status(readings, day, topic)
            if not status:
                continue
            names = _window_topics(readings, day, topic, status)
            key = (status, names)
            if (day, key) in seen:
                continue
            seen.add((day, key))
            rows.append((day, key))
    out = []
    for first, last, (status, names) in _runs(rows):
        modifiers, context = set(), set()
        for reading in readings:
            for day in _dates(first, last):
                screen = reading["screening"].get(day, {})
                if any(name in screen.get("topics", []) for name in names):
                    modifiers.update(screen.get("modifiers", []))
                for name in names:
                    sample = reading["topics"].get(name, {}).get(day)
                    if sample:
                        context.update((sample.get("career_context") or {}).keys())
        out.append(
            {
                "status": status,
                "topics": list(names),
                "start": first,
                "end": last,
                "contacts": _contacts(readings, first, last, names),
                "modifiers": sorted(modifiers),
                "context": sorted(context),
            }
        )
    return out


def _shared_aspects(
    readings: list[dict], natal: list[dict], start: date, days: int
) -> list[dict]:
    rows = []
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        found = []
        for reading, n in zip(readings, natal):
            snapshot = reading["snapshots"].get(date.fromisoformat(day))
            if snapshot:
                found.extend(
                    shared_aspects(
                        snapshot["transits"], n["references"], snapshot["periods"]
                    )
                )
        if len(found) != len(readings) or not found:
            continue
        first = found[0]
        keys = {
            (
                row["sign"],
                row["jupiter_sign"],
                row["saturn_sign"],
                tuple(sorted(row["houses"].items())),
                row["both_period_lords"],
            )
            for row in found
        }
        if len(keys) != 1:
            continue
        sign, jupiter, saturn, houses, both = next(iter(keys))
        rows.append((day, (sign, jupiter, saturn, houses, both)))
    return [
        {
            "start": first,
            "end": last,
            "sign": sign,
            "jupiter_sign": jupiter,
            "saturn_sign": saturn,
            "houses": dict(houses),
            "both_period_lords": both,
        }
        for first, last, (sign, jupiter, saturn, houses, both) in _runs(rows)
    ]


def _references(
    readings: list[dict], topics: list[str], start: date, days: int
) -> tuple:
    rows, counts = (
        [],
        {name: {"lagna_days_all": 0, "lagna_days_any": 0} for name in topics},
    )
    for offset in range(days):
        day = (start + timedelta(days=offset)).isoformat()
        comparisons = [
            reading["screening"].get(day, {}).get("reference_comparison", {})
            for reading in readings
        ]
        for topic in topics:
            lagna = [topic in item.get("lagna", []) for item in comparisons]
            counts[topic]["lagna_days_all"] += int(all(lagna))
            counts[topic]["lagna_days_any"] += int(any(lagna))
            agreed = tuple(
                name
                for name in REFERENCES
                if all(topic in item.get(name, []) for item in comparisons)
            )
            if len(agreed) >= 2:
                rows.append((day, (topic, agreed)))
    windows = [
        {"topic": topic, "references": list(names), "start": first, "end": last}
        for first, last, (topic, names) in _runs(rows)
    ]
    return windows, counts


def _houses(
    readings: list[dict], template: list[dict], start: date, days: int
) -> list[dict]:
    out = []
    for row in template:
        number = row["number"]
        all_days = any_days = 0
        for offset in range(days):
            day = (start + timedelta(days=offset)).isoformat()
            present = [
                number in reading["house_days"] and day in reading["house_days"][number]
                for reading in readings
            ]
            all_days += int(all(present))
            any_days += int(any(present))
        out.append(
            {
                "number": number,
                "name": row["name"],
                "themes": row["themes"],
                "days_all": all_days,
                "days_any": any_days,
            }
        )
    return out


def build_outlook(
    births: list[str], lat: float, lon: float, start: date, end: date
) -> dict:
    """Combine the engine's indications for several candidate birth times."""
    births = list(births)
    if not births:
        raise ValueError("give at least one birth time")
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("latitude must be within ±90° and longitude within ±180°")
    if start > end:
        raise ValueError("END must be on or after START")
    days = (end - start).days + 1
    natal = [_natal(birth, lat, lon) for birth in births]
    readings = [_read(birth, lat, lon, start, end) for birth in births]
    topics = list(readings[0]["topics"])
    reference_windows, topic_days = _references(readings, topics, start, days)
    return {
        "candidates": births,
        "start": start.isoformat(),
        "end": end.isoformat(),
        "days": days,
        "timezone": readings[0]["timezone"],
        "natal": natal,
        "periods": _periods(readings, start, days),
        "windows": _windows(readings, start, days, topics),
        "shared_aspect_windows": _shared_aspects(readings, natal, start, days),
        "reference_windows": reference_windows,
        "topics": topic_days,
        "houses": _houses(readings, readings[0]["houses"], start, days),
    }
