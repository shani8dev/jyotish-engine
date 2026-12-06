"""Markdown presentation for a traditional Jyotish outlook."""

from collections import defaultdict
from datetime import date, timedelta


TOPIC_LABELS = {
    "career": "Career and responsibilities",
    "pay": "Pay and finances",
    "home": "Home and property",
    "relationship": "Relationships",
    "travel": "Travel",
    "worship": "Worship",
    "care_obligations": "Care and obligations",
}
REFERENCES = {"lagna": "Ascendant", "moon": "Moon", "sun": "Sun"}
STATUS = {
    "traditional_indication": "shared indication",
    "mixed": "mixed indication",
    "competing_topics": "tied indications",
    "birth_time_dependent": "depends on birth time",
    "no_call": "no indication",
}
CONTEXT = {
    "work_location": "work location",
    "pay_or_gains": "pay",
    "negotiation_or_contract": "contracts",
    "outside_capital_or_shared_resources": "shared resources",
    "independent_work_or_clients": "independent work or clients",
}


def _date_range(start: str, end: str) -> str:
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    if first.year != last.year:
        return f"{first:%b} {first.day}, {first.year} – {last:%b} {last.day}, {last.year}"
    if first.month != last.month:
        return f"{first:%b} {first.day} – {last:%b} {last.day}, {last.year}"
    days = str(first.day) if first == last else f"{first.day}–{last.day}"
    return f"{first:%b} {days}, {last.year}"


def _month_highlights(report):
    """Display up to three distinct topic combinations per calendar month."""
    first = date.fromisoformat(report["start"])
    last = date.fromisoformat(report["end"])
    cursor = first
    while cursor <= last:
        following = (cursor.replace(day=28) + timedelta(days=4)).replace(day=1)
        left, right = cursor.isoformat(), min(following - timedelta(days=1), last).isoformat()
        options = []
        for window in report["windows"]:
            start, end = max(left, window["start"]), min(right, window["end"])
            if end < start or window["status"] == "no_call":
                continue
            contacts = [c for c in window["contacts"] if start <= c["date"] <= end]
            closest = min(contacts, key=lambda c: c["orb_max"], default=None)
            rank = (list(STATUS).index(window["status"]), closest is None,
                    closest["orb_max"] if closest else 0, start)
            options.append((rank, start, end, window, closest))
        chosen = {}
        for _, start, end, window, closest in sorted(options, key=lambda item: item[0]):
            key = tuple(sorted(window["topics"]))
            chosen.setdefault(key, (start, end, window, closest))
            if len(chosen) == 3:
                break
        yield cursor.strftime("%B %Y"), sorted(chosen.values(), key=lambda item: item[0])
        cursor = following


def _window_text(start, end, window, closest):
    topics = ", ".join(TOPIC_LABELS[name] for name in window["topics"])
    label = f"{topics} ({STATUS[window['status']]})" if topics else STATUS[window["status"]]
    clauses = [f"**{_date_range(start, end)}** — {label}."]
    if closest:
        day = date.fromisoformat(closest["date"])
        clauses.append(f"{closest['planet']} near natal {closest['natal_planet']} "
                       f"on {day:%b} {day.day} (within {closest['orb_max']:.2f}° across birth times).")
    if window["modifiers"]:
        clauses.append(f"The rule flags {', '.join(window['modifiers'])}.")
    if "career" in window["topics"] and window["context"]:
        related = [label for key, label in CONTEXT.items() if key in window["context"]]
        if related:
            clauses.append(f"Related houses cover {', '.join(related)}.")
    return " ".join(clauses)


def _dasha_text(report):
    periods = report["periods"]
    result = []
    for level, label in (("mahadasha", "Mahadasha"), ("antardasha", "antardasha")):
        values = {p["lords"][level] for p in periods}
        if len(values) == 1 and None not in values:
            result.append(f"{label} of {values.pop()} throughout")
    counts = []
    for level in ("pratyantardasha", "sukshma"):
        days = sum((date.fromisoformat(p["end"]) - date.fromisoformat(p["start"])).days + 1
                   for p in periods if p["lords"][level] is not None)
        counts.append(f"{level} on {days}/{report['days']} days")
    prefix = ". ".join(result)
    return (prefix + ". " if prefix else "") + "The noon samples agree on " + " and ".join(counts) + "."


def render_outlook(report: dict) -> str:
    """Render a report from the engine without adding to its event indications."""
    span = _date_range(report["start"], report["end"])
    lines = ["# Jyotish outlook", "",
             f"{span} · {report['timezone']} · {report['days']} days", "",
             "**Birth times checked** " + ", ".join(f"`{birth}`" for birth in report["candidates"])]
    for field, labels in (("references", REFERENCES), ("varga_ascendants",
                          {"D4": "D4 (property)", "D9": "D9 (partnership)", "D10": "D10 (career)"})):
        parts = []
        for key, label in labels.items():
            values = sorted({n[field][key] for n in report["natal"] if key in n[field]})
            if values:
                parts.append(f"{label} {' / '.join(values)}")
        if parts:
            lines.extend(["", ", ".join(parts) + "."])
    lines.extend(["", _dasha_text(report), "", "## Monthly indications", "",
                  "Each month shows up to three distinct topic combinations. Shared indications take "
                  "priority, followed by mixed readings and ties. Closer sampled contacts break ties."])
    for month, highlights in _month_highlights(report):
        lines.extend(["", f"### {month}", ""])
        if highlights:
            lines.extend("- " + _window_text(*item) for item in highlights)
        else:
            lines.append("No topic qualified in the sampled charts during this part of the month.")

    if report["shared_aspect_windows"]:
        lines.extend(["", "## Jupiter and Saturn", ""])
        for item in report["shared_aspect_windows"]:
            houses = [f"house {number} from the {REFERENCES[key]}"
                      for key, number in item["houses"].items() if number is not None]
            placement = f" ({', '.join(houses)})" if houses else ""
            line = (f"- **{_date_range(item['start'], item['end'])}** — Jupiter from "
                    f"{item['jupiter_sign']} and Saturn from {item['saturn_sign']} "
                    f"both aspect {item['sign']}{placement}.")
            if item["both_period_lords"]:
                line += " Both planets also govern the major and subperiod."
            lines.append(line)

    lines.extend(["", "## Reading from the ascendant, Moon and Sun", "",
                  "The same transit can correspond to different houses in the three readings. "
                  "The counts below show calendar days with a qualifying ascendant indication.", "",
                  "| Topic | All birth times | Any birth time | Other reference evidence |",
                  "|---|---:|---:|---|"])
    by_topic = defaultdict(list)
    for item in report["reference_windows"]:
        by_topic[item["topic"]].append(item)
    for topic, facts in report["topics"].items():
        options = by_topic[topic]
        if options:
            example = min(options, key=lambda row: (-len(row["references"]), row["start"]))
            references = " + ".join(REFERENCES[key] for key in example["references"])
            evidence = f"{references}, {_date_range(example['start'], example['end'])}"
        else:
            evidence = "No shared two-reference window"
        lines.append(f"| {TOPIC_LABELS[topic]} | {facts['lagna_days_all']} | "
                     f"{facts['lagna_days_any']} | {evidence} |")
    lines.extend(["", "Each example uses the window with the most agreeing references, taking the "
                  "earliest in a tie. Zero days means the rule made no call.", "",
                  "## Twelve houses", "",
                  "| House | Traditional themes | All birth times | Any birth time |",
                  "|---|---|---:|---:|"])
    for house in report["houses"]:
        lines.append(f"| {house['number']} · {house['name']} | {', '.join(house['themes'])} | "
                     f"{house['days_all']} | {house['days_any']} |")
    lines.extend(["", "The dates describe traditional indications. Agreement among birth times "
                  "measures the stability of the reading. The likelihood and outcome of any event "
                  "remain unknown."])
    return "\n".join(lines)
