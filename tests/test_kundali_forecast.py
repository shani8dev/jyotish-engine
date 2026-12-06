"""The days ahead for a saved birth (bridge/kundali_forecast.py).

Each rule is checked against the positions it is built on, computed here
independently, so a wrong offset (the 8th sign is +7, not +8; the tara counts
from the birth star inclusively) fails.
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "jyotish"))
import astronomy as a  # noqa: E402
import kundali_forecast as f  # noqa: E402
from kundali_indications import (  # noqa: E402
    _combustion, _evidence, _natal_context, _period_pairs, _planet_conditions,
    _screen_day, _sign_condition, _strength, _vedha,
)
from kundali_strength import aspect_virupas, division_longitude, planetary_strength  # noqa: E402
from kundali_verify import evaluate  # noqa: E402

BIRTH = ("1990-01-01T12:00@Asia/Kolkata", 18.5204, 73.8567)   # Moon in Aquarius, Dhanishta


def _moon_sid(when: datetime) -> float:
    jd = a.julian_day(when.strftime("%Y-%m-%dT%H:%M:%SZ"))
    return (a._moon_longitude(jd) - a.ayanamsa_lahiri(jd)) % 360


def test_chandrashtama_is_the_moon_in_the_eighth_sign_from_the_birth_moon():
    out = f.forecast(*BIRTH, start=date(2026, 11, 26), days=30)
    flagged = [d["date"] for d in out["days"] if any(r["code"] == "chandrashtama" for r in d["reasons"])]
    assert flagged, "no chandrashtama in a month: the Moon passes every sign"
    virgo = a.SIGNS.index("Virgo")            # 8th from Aquarius
    for day in flagged:
        y, m, dd = map(int, day.split("-"))
        signs = {int(_moon_sid(datetime(y, m, dd, h, tzinfo=timezone.utc)) // 30) for h in (0, 6, 12, 18)}
        assert virgo in signs, day
    # and a day the Moon is nowhere near Virgo is not flagged
    for d in out["days"]:
        y, m, dd = map(int, d["date"].split("-"))
        signs = {int(_moon_sid(datetime(y, m, dd, h, tzinfo=timezone.utc)) // 30) for h in (0, 6, 12, 18)}
        if virgo not in signs:
            assert all(r["code"] != "chandrashtama" for r in d["reasons"]), d


def test_tara_counts_from_the_birth_star():
    out = f.forecast(*BIRTH, start=date(2026, 11, 26), days=9)
    birth = int(_moon_sid(datetime(1990, 1, 1, 6, 30, tzinfo=timezone.utc)) // (360 / 27))
    for d in out["days"]:
        y, m, dd = map(int, d["date"].split("-"))
        naks = [int(_moon_sid(datetime(y, m, dd, h, tzinfo=timezone.utc)) // (360 / 27)) for h in (0, 6, 12, 18)]
        assert d["tara"] in {f.TARAS[((n - birth) % 27) % 9] for n in naks}
        if d["tara"] in f.HARD_TARAS:
            assert d["tone"] in ("caution", "difficult")


def test_now_knows_the_running_periods_and_saturn():
    out = f.forecast(*BIRTH, start=date(2026, 11, 26), days=1)
    now = out["now"]
    assert now["moon_sign"] == "Aquarius"
    assert now["mahadasha"]["lord"] == "Saturn"
    # Saturn has been in Pisces since 2025: the 2nd from Aquarius, Sade Sati setting
    assert now["saturn_from_moon"] == 2 and now["saturn"] == "sade_sati_setting"


def test_a_period_that_begins_inside_the_days_is_listed():
    out = f.forecast(*BIRTH, start=date(2027, 2, 5), days=10)
    begun = [c for c in out["changes"] if c["kind"] == "antardasha"]
    assert begun and begun[0]["lord"] == "Mercury" and begun[0]["within"] == "Saturn", out["changes"]


def test_the_bridge_answers_json():
    r = subprocess.run([sys.executable, str(ROOT / "jyotish/kundali_forecast.py"), BIRTH[0], str(BIRTH[1]),
                        str(BIRTH[2]), "2026-11-26", "7"], capture_output=True, text=True, timeout=60)
    data = json.loads(r.stdout)
    assert r.returncode == 0 and len(data["days"]) == 7 and "now" in data
    r = subprocess.run([sys.executable, str(ROOT / "jyotish/kundali_forecast.py")], capture_output=True, text=True)
    assert r.returncode == 2 and "usage" in json.loads(r.stdout)["error"]


def test_opt_in_indications_use_local_samples_and_keep_nadi_separate():
    r = subprocess.run([sys.executable, str(ROOT / "jyotish/kundali_forecast.py"), BIRTH[0], str(BIRTH[1]),
                        str(BIRTH[2]), "2027-01-21", "3", "--indications"],
                       capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stdout
    data = json.loads(r.stdout)
    out = data["indications"]
    assert out["timezone"] == "Asia/Kolkata"
    assert out["days"][0]["at"] == "2027-01-21T12:00:00+05:30"
    assert set(out["days"][0]["periods"]) == {"mahadasha", "antardasha", "pratyantardasha", "sukshma"}
    assert [row["number"] for row in out["houses"]] == list(range(1, 13))
    assert all(row["themes"] and row["significators"] for row in out["houses"])
    assert all(row["lord_condition"] == out["natal_planet_conditions"][row["lord"]]["condition"]
               for row in out["houses"])
    assert set(out["days"][0]["planet_conditions"]) == set(out["days"][0]["transits"])
    assert set(out["screening"][0]["reference_comparison"]) == {"lagna", "moon", "sun"}
    assert {int(offset) for offset in out["days"][0]["birth_time_sensitivity"]["lords_by_offset_minutes"]} == {-5, -2, 0, 2, 5}
    assert len(out["days"][0]["period_pairs"]) == 6
    assert len(out["natal_divisional_charts"]) == 16
    sun = out["natal_planet_conditions"]["Sun"]["shadbala"]
    assert math.isclose(sun["total_virupas"], sum(sun[key] for key in
                        ("sthana", "dig", "kala", "cheshta", "naisargika", "drik")), abs_tol=0.0004)
    assert set(sun["saptavargaja"]) == {"D1", "D2", "D3", "D7", "D9", "D12", "D30"}
    assert out["strength_coverage"]["natal_complete"] and sun["total_virupas"] > 0
    assert all(name in out["topics"] for row in out["screening"] for name in row["topics"])
    assert out["nadi"]["anchors"]["career"]["planet"] == "Saturn"
    assert "jupiter_in_natal_ketu_sign" in out["days"][0]["nadi_transits"]
    assert all("nadi" not in topic for topic in out["topics"].values())
    baseline = f.forecast(*BIRTH, start=date(2027, 1, 21), days=3)
    assert "indications" not in baseline
    assert [day["date"] for day in data["days"]] == [day["date"] for day in baseline["days"]]


def test_forecast_can_abstain_when_all_samples_predate_birth():
    out = f.forecast(*BIRTH, start=date(1989, 12, 30), days=1, indications=True)["indications"]
    assert not out["days"]
    assert all(topic["status"] == "no_call" and not topic["windows"] for topic in out["topics"].values())
    assert len(out["houses"]) == 12
    assert all(row["status"] == "no_call" and not row["windows"] for row in out["houses"])


def test_derived_house_changes_the_reference_without_changing_the_natal_moon():
    day = date(2027, 1, 21)
    natal = f.forecast(*BIRTH, start=day, days=1, indications=True)["indications"]
    derived = f.forecast(*BIRTH, start=day, days=1, reference_house=4)["indications"]
    assert derived["reference_house"] == 4
    assert a.SIGNS.index(derived["reference_sign"]) == (a.SIGNS.index(natal["reference_sign"]) + 3) % 12
    for p, transit in natal["days"][0]["transits"].items():
        turned = derived["days"][0]["transits"][p]
        assert turned["from_ascendant"] == transit["from_ascendant"]
        assert turned["from_moon"] == transit["from_moon"]
        assert turned["from_reference"] == (transit["from_ascendant"] - 4) % 12 + 1
    first_house = derived["houses"][0]
    fourth_house = natal["houses"][3]
    assert first_house["sign"] == fourth_house["sign"]
    assert first_house["lord"] == fourth_house["lord"]
    assert first_house["natal_occupants"] == fourth_house["natal_occupants"]
    assert first_house["lord_natal_house"] == (fourth_house["lord_natal_house"] - 4) % 12 + 1
    assert first_house["bhava_bala"] == fourth_house["bhava_bala"]


def test_screen_reports_competing_topics_and_vedha_separately():
    day = date(2027, 1, 21)
    evidence = {"contacts": [{"planet": "Jupiter"}],
                "transit_checks": [{"planet": "Jupiter", "vedha_blockers": ["Saturn"]}]}
    assert _screen_day(day, {"home": ((0, 0.5), evidence)})["status"] == "mixed"
    assert _screen_day(day, {"home": ((0, 0.5), evidence),
                             "career": ((0, 1.5), evidence)})["status"] == "competing_topics"


def test_moon_cannot_confirm_itself_and_an_unrelated_period_lord_is_insufficient():
    natal = {"Moon": 95.0, "Jupiter": 97.0}
    transit = {"Moon": 95.0, "Jupiter": 125.0}
    periods = {"mahadasha": "Moon", "antardasha": "Jupiter"}
    assert _evidence((4,), ("Moon", "Jupiter"), natal, transit, 0, 0, 3, periods, {}) is None


def test_vedha_reciprocal_exceptions_and_no_sukshma_only_window():
    transit = {"Sun": 60.0, "Moon": 180.0, "Mercury": 30.0, "Saturn": 240.0, "Mars": 245.0}
    assert _vedha("Sun", transit, 0)["vedha_blockers"] == ["Mars"]
    assert _vedha("Moon", transit, 0)["vedha_blockers"] == []
    periods = {"mahadasha": "Jupiter", "sukshma": "Venus"}
    judgment = {"house": 7, "lord": "Venus", "occupants": [], "aspectors": [], "karakas": ["Venus"]}
    natal = {"Jupiter": 69.0, "Venus": 95.0}
    assert _evidence((7,), ("Sun", "Moon"), natal, transit, 0, 0, 0, periods, {},
                     judgments=[judgment], stable_periods={"mahadasha": "Jupiter"}) is None


def test_dignity_distinguishes_moolatrikona_from_exaltation_and_ownership():
    assert _sign_condition("Moon", "Taurus", 3.0) == "exalted"
    assert _sign_condition("Moon", "Taurus", 3.01) == "moolatrikona"
    assert _sign_condition("Mercury", "Virgo", 15.0) == "exalted"
    assert _sign_condition("Mercury", "Virgo", 17.0) == "moolatrikona"
    assert _sign_condition("Mercury", "Virgo", 22.0) == "own_sign"
    assert _sign_condition("Jupiter", "Capricorn", 22.0) == "debilitated"
    assert _sign_condition("Rahu", "Taurus", 3.0) is None


def test_full_sign_aspects_and_reference_houses_have_the_right_offset():
    positions = {"Sun": 121.0, "Moon": 292.0, "Mars": 188.0, "Mercury": 142.0,
                 "Venus": 156.0, "Jupiter": 275.0, "Saturn": 355.0, "Rahu": 147.0, "Ketu": 327.0}
    facts = _planet_conditions(positions, dict.fromkeys(positions, 1.0), positions, 0, 15, 285)
    assert facts["Mars"]["aspect_houses"] == [10, 1, 2]
    assert facts["Saturn"]["aspect_houses"] == [2, 6, 9]
    assert facts["Venus"]["aspected_by"] == ["Jupiter", "Saturn"]
    assert facts["Jupiter"]["mutual_sign_exchange"]
    assert facts["Jupiter"]["from_own_signs"] == {"Sagittarius": 2, "Pisces": 11}
    assert facts["Jupiter"]["degrees_from_debilitation_point"] == 0
    assert facts["Rahu"]["aspect_houses"] == []
    assert facts["Jupiter"]["natal_aspect_orbs"]["Venus"] == 1
    assert facts["Venus"]["baladi_avastha"] == "vriddha"
    _natal_context(positions, facts, 0)
    assert facts["Jupiter"]["condition"] == "debilitated"
    assert facts["Jupiter"]["house_roles"]["owned_houses"] == [9, 12]
    assert {"verse": "Phaladeepika 7.29", "condition": "exaltation_sign_lord", "planet": "Moon",
            "kendras": {"lagna": 10, "moon": 1}} in facts["Jupiter"]["neecha_bhanga"]
    pairs = _period_pairs({"mahadasha": "Jupiter", "antardasha": "Saturn"}, positions, facts, 0)
    assert pairs[0]["exchange"] == {"houses": [10, 12], "class": "Dainya"}
    assert pairs[0]["inner_from_outer"] == 3 and pairs[0]["outer_from_inner"] == 11


def test_combustion_uses_a_smaller_limit_for_retrograde_mercury_and_venus():
    assert _combustion("Mercury", 13, False) == (True, 14)
    assert _combustion("Mercury", 13, True) == (False, 12)
    assert _combustion("Venus", 9, False) == (True, 10)
    assert _combustion("Venus", 9, True) == (False, 8)
    assert _combustion("Rahu", 0, True) == (None, None)


def test_degree_strength_endpoints_and_actual_angles():
    strong = _strength("Saturn", 200, 200, 20, 290, "Libra")
    weak = _strength("Saturn", 20, 200, 20, 290, "Aries")
    assert strong == {"uchcha_virupas": 60, "dig_virupas": 60, "naisargika_virupas": 8.5714,
                      "kendradi_virupas": 60, "ojhayugma_virupas": 30, "drekkana_virupas": 0}
    assert weak["uchcha_virupas"] == weak["dig_virupas"] == 0
    assert _strength("Saturn", 15, 200, 20, 290, "Aries")["drekkana_virupas"] == 15


def test_degree_aspects_and_solar_lunar_hora():
    assert [aspect_virupas("Sun", 0, angle) for angle in (30, 60, 90, 120, 150, 180, 300)] == [
        0, 15, 45, 30, 0, 60, 0]
    assert aspect_virupas("Mars", 315, 45) == aspect_virupas("Jupiter", 0, 120) == 60
    assert aspect_virupas("Saturn", 0, 270) == 60
    assert [int(division_longitude(lon, "D2") // 30) for lon in (0, 15, 30, 45)] == [4, 3, 3, 4]


def test_sunrise_dependent_strength_is_unavailable_during_polar_day():
    moment = datetime(2027, 6, 21, 12, tzinfo=timezone.utc)
    jd = a.julian_day(moment.isoformat())
    positions = {"Sun": 121.0, "Moon": 292.0, "Mars": 188.0, "Mercury": 188.5,
                 "Venus": 156.0, "Jupiter": 275.0, "Saturn": 355.0, "Rahu": 147.0, "Ketu": 327.0}
    facts = _planet_conditions(positions, dict.fromkeys(positions, 1.0), positions, 0, 15, 285)
    wars, complete = planetary_strength(positions, facts, moment, jd, 89, 0)
    assert not complete and facts["Sun"]["shadbala"]["total_virupas"] is None
    assert facts["Sun"]["shadbala"]["sthana"] > 0
    assert len(wars) == 1 and wars[0]["planets"] == ["Mars", "Mercury"]
    assert "transfer_virupas" not in wars[0]


def test_frozen_score_keeps_abstentions_and_missed_events():
    days = ["2027-02-01", "2027-02-02"]
    rows = [{"date": day, "topics": topics, "reference_comparison": {
        "lagna": dict.fromkeys(topics), "moon": {}, "sun": {}}}
            for day, topics in zip(days, (["career"], []))]
    forecast = {"indications": {"rule_profile": "4", "screening": rows, "topics": {"career": {}}}}
    observed = [{"date": day, "topics": ["career"]} for day in days]
    baseline = [{"date": day, "topics": []} for day in days]
    scores = evaluate(forecast, observed, baseline)
    assert scores["forecast"]["coverage"] == scores["forecast"]["topic_recall"] == 0.5
    assert scores["forecast"]["missed_event_days"] == 1
    assert scores["baseline"]["missed_event_days"] == 2


def test_sade_sati_is_in_now_and_a_phase_that_begins_is_a_change():
    out = f.forecast(*BIRTH, start=date(2026, 11, 26), days=3)
    ss = out["now"]["sade_sati"]
    assert ss["running"] and ss["phase"] == "setting" and ss["phases"][0]["end"].startswith("2027-06-0")
    # Saturn enters Aquarius (the 12th from a Pisces Moon) in 2023: for a Pisces
    # Moon the rising phase begins in that window - here, for this Aquarius Moon,
    # the next Sade Sati is decades away, so no phase begins in three days
    assert not [c for c in out["changes"] if c["kind"] == "sade_sati"]
    # a window over Saturn's 2025 move into Pisces: the setting phase begins
    out = f.forecast(*BIRTH, start=date(2025, 3, 25), days=10)
    assert [c for c in out["changes"] if c["kind"] == "sade_sati" and c["phase"] == "setting"], out["changes"]
