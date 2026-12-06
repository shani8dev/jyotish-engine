#!/usr/bin/env python3
"""Command-line client for a date-range outlook across candidate birth times."""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, time
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError


def candidate_births(birth: str, times: str | None) -> list[str]:
    """Use alternative clock times on the birth's local date in its original zone."""
    local, marker, zone = birth.strip().partition("@")
    if len(local) == 10:
        local += "T12:00"
    recorded = datetime.fromisoformat(local.replace("Z", "+00:00"))
    suffix = ""
    if marker:
        if recorded.tzinfo is not None:
            raise ValueError("supply either a zone name or a UTC offset in BIRTH")
        suffix = "@" + ZoneInfo(zone.strip()).key

    candidates = [recorded]
    if times is not None:
        for value in times.split(","):
            try:
                clock = time.fromisoformat(value.strip())
            except ValueError:
                raise ValueError(f"invalid local birth time {value!r}; use HH:MM or HH:MM:SS") from None
            if clock.tzinfo is not None:
                raise ValueError("alternative clock times use the zone of BIRTH")
            candidates.append(datetime.combine(recorded.date(), clock, tzinfo=recorded.tzinfo))
    return [moment.isoformat() + suffix for moment in dict.fromkeys(candidates)]


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog=argv[0], allow_abbrev=False,
        description="Compare traditional indications across birth times over an inclusive local date range.")
    parser.add_argument("birth", metavar="BIRTH", help="local ISO time with @Zone, ISO time with offset, or UTC")
    parser.add_argument("lat", type=float, metavar="LAT")
    parser.add_argument("lon", type=float, metavar="LON")
    parser.add_argument("start", type=date.fromisoformat, metavar="START", help="first local date, YYYY-MM-DD")
    parser.add_argument("end", type=date.fromisoformat, metavar="END", help="last local date, YYYY-MM-DD")
    parser.add_argument("--times", help="additional local birth times on the same date, e.g. 23:00,23:05,23:10")
    parser.add_argument("--format", choices=["markdown", "json"], default="markdown", help="default: markdown")
    args = parser.parse_args(argv[1:])
    try:
        births = candidate_births(args.birth, args.times)
        if not -90 <= args.lat <= 90 or not -180 <= args.lon <= 180:
            raise ValueError("latitude must be within ±90° and longitude within ±180°")
        if args.start > args.end:
            raise ValueError("END must be on or after START")
        from kundali_outlook import build_outlook

        report = build_outlook(births, args.lat, args.lon, args.start, args.end)
    except (ValueError, OverflowError, ZoneInfoNotFoundError) as exc:
        parser.error(str(exc))
    if args.format == "markdown":
        from kundali_outlook_text import render_outlook

        print(render_outlook(report))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
