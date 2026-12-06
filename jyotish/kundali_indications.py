"""Traceable traditional indications using a Lahiri whole-sign natal chart."""

from datetime import date, datetime, timedelta, timezone
from itertools import combinations
from zoneinfo import ZoneInfo

import astronomy
from kundali_strength import bhava_strength, division_longitude, planetary_strength
from jyotish_functional import GEMSTONES, functional_nature
from jyotish_phaladeepika import _parivartana_class
from jyotish_uttara import ENEMIES, FRIENDS


PLANETS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn", "Rahu", "Ketu")
RULERS = ("Mars", "Venus", "Mercury", "Moon", "Sun", "Mercury",
          "Venus", "Mars", "Jupiter", "Saturn", "Saturn", "Jupiter")
TOPICS = {
    "career": ((10,), ("Mercury", "Sun", "Saturn", "Jupiter")),
    "pay": ((2, 11), ("Venus", "Mercury", "Jupiter", "Saturn")),
    "home": ((4,), ("Moon", "Venus", "Jupiter")),
    "relationship": ((7,), ("Venus", "Mars", "Jupiter")),
    "travel": ((3, 9), ("Mercury", "Mars", "Jupiter")),
    "worship": ((9,), ("Jupiter", "Sun")),
    "care_obligations": ((6, 12), ("Mars", "Saturn", "Moon", "Jupiter")),
}
# The significators follow Phaladeepika 15.17. The themes group familiar
# modern examples under the traditional house meanings.
HOUSE_TOPICS = {
    1: ("Tanu", ("identity", "body", "vitality", "temperament", "initiative"), ("Sun",)),
    2: ("Dhana", ("family", "speech", "food", "savings", "possessions"), ("Jupiter",)),
    3: ("Sahaja", ("younger siblings", "courage", "communication", "skills", "short trips"), ("Mars",)),
    4: ("Sukha", ("mother", "home", "property", "vehicles", "sense of security"), ("Moon", "Mercury")),
    5: ("Putra", ("children", "creativity", "learning", "romance", "recreation", "speculation"), ("Jupiter",)),
    6: ("Ari", ("service", "daily work", "debts", "disputes", "health routines"), ("Saturn", "Mars")),
    7: ("Yuvati", ("marriage", "partnerships", "clients", "contracts", "negotiations"), ("Venus",)),
    8: ("Randhra", ("inheritance", "shared assets", "intimacy", "secrets", "longevity", "major transitions"), ("Saturn",)),
    9: ("Dharma", ("father", "mentors", "higher learning", "belief", "pilgrimage", "long journeys"), ("Sun", "Jupiter")),
    10: ("Karma", ("career", "responsibility", "authority", "reputation", "public work"), ("Jupiter", "Sun", "Mercury", "Saturn")),
    11: ("Labha", ("income gains", "friends", "older siblings", "networks", "goals"), ("Jupiter",)),
    12: ("Vyaya", ("expenses", "loss", "foreign places", "sleep", "privacy", "retreat", "spiritual release"), ("Saturn",)),
}
LEVELS = ("mahadasha", "antardasha", "pratyantardasha", "sukshma")
BIRTH_TIME_OFFSETS = (-5, -2, 0, 2, 5)
TOPIC_VARGAS = {
    "career": ("D10", 10), "pay": ("D2", 2), "home": ("D4", 4),
    "relationship": ("D9", 7), "worship": ("D20", 9),
    2: ("D2", 2), 3: ("D3", 3), 4: ("D4", 4), 5: ("D7", 5),
    7: ("D9", 7), 9: ("D12", 9), 10: ("D10", 10),
}
VARGA_CODES = tuple(astronomy.VARGA_NAMES)
CAREER_CONTEXT = {
    "pay_or_gains": (2, 11),
    "work_location": (4, 12),
    "negotiation_or_contract": (7,),
    "outside_capital_or_shared_resources": (8, 11),
    "independent_work_or_clients": (3, 7),
}
KAKSHA_LORDS = ("Saturn", "Jupiter", "Mars", "Sun", "Venus", "Mercury", "Moon", "Ascendant")
EXALTATION_DEGREES = {"Sun": 10, "Moon": 3, "Mars": 28, "Mercury": 15,
                      "Jupiter": 5, "Venus": 27, "Saturn": 20}
MOOLATRIKONA_RANGES = {"Sun": (0, 20), "Moon": (3, 30), "Mars": (0, 12),
                       "Mercury": (15, 20), "Jupiter": (0, 10), "Venus": (0, 15),
                       "Saturn": (0, 20)}
BALADI_STATES = ("bala", "kumara", "yuva", "vriddha", "mrita")
NATURAL_STRENGTH_ORDER = ("Saturn", "Mars", "Mercury", "Jupiter", "Venus", "Moon", "Sun")
STRENGTH_DECANS = {"Sun": 0, "Mars": 0, "Jupiter": 0, "Moon": 2,
                   "Venus": 2, "Mercury": 1, "Saturn": 1}
RETROGRADE_COMBUSTION_ORBS = {"Mercury": 12, "Venus": 8}
VEDHA = {
    "Sun": {3: 9, 6: 12, 10: 4, 11: 5},
    "Moon": {1: 5, 3: 9, 6: 12, 7: 2, 10: 4, 11: 8},
    "Mars": {3: 12, 6: 9, 11: 5},
    "Mercury": {2: 5, 4: 3, 6: 9, 8: 1, 10: 8, 11: 12},
    "Jupiter": {2: 12, 5: 4, 7: 3, 9: 10, 11: 8},
    "Venus": {1: 8, 2: 7, 3: 1, 4: 10, 5: 9, 8: 5, 9: 11, 11: 3, 12: 6},
    "Saturn": {3: 12, 6: 9, 11: 5},
}
VEDHA_EXCEPTION = {"Sun": "Saturn", "Saturn": "Sun", "Moon": "Mercury", "Mercury": "Moon"}
SOURCES = {
    "house_and_lord": "Phaladeepika 15",
    "house_themes": "Brihat Parashara Hora Shastra, Judging the Houses; Phaladeepika 15–16",
    "house_significators": "Phaladeepika 15.17",
    "planet_conditions": "Brihat Parashara Hora Shastra 3.49–55 and Graha Sphuta Drishti",
    "planet_strength": "Brihat Parashara Hora Shastra, planetary strength and Baladi Avastha",
    "combustion": "Surya Siddhanta 9.6–9, applied here to longitude separation",
    "period_and_transit": "Phaladeepika 20; Brihat Parashara Hora Shastra, Antardasha Calculation",
    "vedha": "Phaladeepika 26.3–8",
    "ashtakavarga": "Phaladeepika 23.10–11",
    "neecha_bhanga": "Phaladeepika 7.26–30",
    "exchange": "Phaladeepika 6.32",
    "divisional_topics": "Brihat Parashara Hora Shastra 7",
    "shadbala": "Brihat Parashara Hora Shastra 26–28; B.V. Raman, Graha and Bhava Balas (war and timing conventions)",
    "remedies": "Phaladeepika 2.29, 26.49; David Frawley, Ayurvedic Astrology, Vedic Gem Therapy",
}
NADI_ANCHORS = {"career": "Saturn", "relationships": "Venus", "education": "Mercury"}


def sign(longitude):
    return int(longitude % 360 // 30)


def house(longitude, reference_sign):
    return (sign(longitude) - reference_sign) % 12 + 1


def _angular_distance(first, second):
    return abs((first - second + 180) % 360 - 180)


def _roles(planet, longitude, reference):
    return {
        "occupied_house": house(longitude, reference),
        "owned_houses": [h for h in range(1, 13) if RULERS[(reference + h - 1) % 12] == planet],
        "dispositor": RULERS[sign(longitude)],
    }


def _natal_context(natal, conditions, asc):
    moon = sign(natal["Moon"])
    classification = functional_nature(astronomy.SIGNS[asc])
    for planet, row in conditions.items():
        row["house_roles"] = _roles(planet, natal[planet], asc)
        row["functional_role"] = {
            scheme: ("benefic" if planet in classification[scheme]["functional_benefics"]
                     else "malefic" if planet in classification[scheme]["functional_malefics"]
                     else "unclassified")
            for scheme in ("raman", "strict")
        }
        row["navamsha_dignity"] = _sign_condition(
            planet, row["navamsha"], astronomy.varga_longitude(natal[planet], "D9") % 30)
        if row["condition"] != "debilitated":
            row["neecha_bhanga"] = []
            continue
        debility_lord = row["sign_lord"]
        exaltation_lord = RULERS[astronomy.SIGNS.index(row["exaltation_sign"])]
        cancellation = []
        for role, lord in (("debility_sign_lord", debility_lord), ("exaltation_sign_lord", exaltation_lord)):
            anchors = {name: house(natal[lord], anchor) for name, anchor in (("lagna", asc), ("moon", moon))}
            angular = {name: h for name, h in anchors.items() if (h - 1) % 3 == 0}
            if angular:
                cancellation.append({"verse": "Phaladeepika 7.29", "condition": role,
                                     "planet": lord, "kendras": angular})
        if (house(natal[exaltation_lord], sign(natal[debility_lord])) - 1) % 3 == 0:
            cancellation.append({"verse": "Phaladeepika 7.27", "condition": "sign_lords_in_mutual_kendras",
                                 "planets": [debility_lord, exaltation_lord]})
        if planet in conditions[debility_lord]["aspects_planets"]:
            cancellation.append({"verse": "Phaladeepika 7.28", "condition": "aspected_by_dispositor",
                                 "planet": debility_lord})
        row["neecha_bhanga"] = cancellation


def _period_pairs(periods, natal, conditions, asc):
    pairs = []
    for outer, inner in combinations(periods, 2):
        first, second = periods[outer], periods[inner]
        first_house, second_house = house(natal[first], asc), house(natal[second], asc)
        exchange = (first != second and conditions[first]["sign_lord"] == second
                    and conditions[second]["sign_lord"] == first)
        pairs.append({
            "outer_level": outer, "inner_level": inner, "outer_lord": first, "inner_lord": second,
            "inner_from_outer": house(natal[second], sign(natal[first])),
            "outer_from_inner": house(natal[first], sign(natal[second])),
            "same_lord": first == second,
            "same_sign": first != second and sign(natal[first]) == sign(natal[second]),
            "outer_aspects_inner": second in conditions[first]["aspects_planets"],
            "inner_aspects_outer": first in conditions[second]["aspects_planets"],
            "exchange": {"houses": sorted((first_house, second_house)),
                         "class": _parivartana_class(first_house, second_house)} if exchange else None,
        })
    return pairs


def _house_judgments(natal, conditions, reference):
    judgments = {}
    for number, (_, _, significators) in HOUSE_TOPICS.items():
        lord = RULERS[(reference + number - 1) % 12]
        occupants = [p for p, lon in natal.items() if house(lon, reference) == number]
        aspectors = [p for p, lon in natal.items() if p in EXALTATION_DEGREES
                     and (number - house(lon, reference)) % 12 + 1 in astronomy._ASPECT_OFFSETS.get(p, (7,))]
        judgments[number] = {
            "house": number, "lord": lord, "karakas": list(significators),
            "occupants": occupants, "aspectors": aspectors,
            "lord_dignity": conditions[lord]["condition"],
            "karaka_dignities": {p: conditions[p]["condition"] for p in significators},
            "lord_strength_ratio": conditions[lord]["shadbala"]["strength_ratio"],
            "karaka_strength_ratios": {p: conditions[p]["shadbala"]["strength_ratio"] for p in significators},
        }
    return judgments


def _house_evidence(judgments, periods):
    links = {}
    for level, planet in periods.items():
        for row in judgments:
            channels = [role for role, members in (
                ("lord", (row["lord"],)), ("occupant", row["occupants"]),
                ("aspect", row["aspectors"]), ("karaka", row["karakas"]),
            ) if planet in members]
            if channels:
                links.setdefault(level, []).append({"house": row["house"], "channels": channels})
    return links


def _varga_chart(code, ascendant, natal):
    reference = sign(division_longitude(ascendant, code))
    return {
        "ascendant": astronomy.SIGNS[reference],
        "planets": {
            p: {"sign": astronomy.SIGNS[sign(value)], **_roles(p, value, reference),
                "dignity": _sign_condition(p, astronomy.SIGNS[sign(value)], value % 30)}
            for p, longitude in natal.items()
            for value in (division_longitude(longitude, code),)
        },
    }


def _division_evidence(key, vargas, birth_variants, periods):
    if key not in TOPIC_VARGAS:
        return None
    code, house_number = TOPIC_VARGAS[key]
    chart = vargas[code]
    stable = all(row["varga_ascendants"][code] == chart["ascendant"] for row in birth_variants)
    if code == "D2":
        # Classical solar/lunar Hora has only two signs. Treat these as Hora
        # placements rather than reading a twelve-house income chart.
        return {"chart": code, "stable_ascendant_in_samples": stable,
                "hora_signs": {level: chart["planets"][p]["sign"] for level, p in periods.items()},
                "structural_periods": []}
    matches = [level for level, p in periods.items() if level != "sukshma"
               and (chart["planets"][p]["occupied_house"] == house_number
                    or house_number in chart["planets"][p]["owned_houses"])
               and all(row["varga_planet_signs"][code][p] == chart["planets"][p]["sign"]
                       for row in birth_variants)]
    return {"chart": code, "house": house_number, "stable_ascendant_in_samples": stable,
            "structural_periods": matches}


def _birth_variants(born, lat, lon):
    rows = []
    for offset in BIRTH_TIME_OFFSETS:
        moment = (born.astimezone(timezone.utc) + timedelta(minutes=offset)).astimezone(born.tzinfo)
        jd = astronomy.julian_day(moment.isoformat())
        chart = _positions(moment, lat, lon)
        ascendant = chart["ascendant"]
        planets = {p["name"]: p["sidereal_longitude"] for p in chart["planets"] if p["name"] in PLANETS}
        rows.append({
            "offset_minutes": offset, "at": moment.isoformat(),
            "lagna": astronomy.SIGNS[sign(ascendant)],
            "moon_longitude": astronomy.sidereal_longitude(astronomy._moon_longitude(jd), jd),
            "varga_ascendants": {code: astronomy.SIGNS[sign(division_longitude(ascendant, code))]
                                 for code in VARGA_CODES},
            "varga_planet_signs": {
                code: {p: astronomy.SIGNS[sign(division_longitude(value, code))] for p, value in planets.items()}
                for code in VARGA_CODES
            },
        })
    return rows


def _period_sensitivity(born, when, variants):
    comparisons = {
        row["offset_minutes"]: _periods(born.astimezone(timezone.utc) + timedelta(minutes=row["offset_minutes"]),
                                        when, row["moon_longitude"])
        for row in variants
    }
    return {
        "lords_by_offset_minutes": comparisons,
        "stable_levels": [level for level in LEVELS
                          if len({periods[level] for periods in comparisons.values()}) == 1],
    }


def _sign_condition(planet, sign_name, degree):
    if planet not in EXALTATION_DEGREES:
        return None
    peak = EXALTATION_DEGREES[planet]
    exalted = sign_name == astronomy.EXALTATION[planet]
    # The Moon and Mercury share their exaltation sign with more specific
    # degree ranges. Keep the exact exaltation point in its own category.
    if exalted and (planet not in ("Moon", "Mercury") or degree <= peak):
        return "exalted"
    if sign_name == astronomy.DEBILITATION[planet]:
        return "debilitated"
    lower, upper = MOOLATRIKONA_RANGES[planet]
    if sign_name == astronomy.MOOLATRIKONA[planet] and lower <= degree < upper:
        return "moolatrikona"
    if sign_name in astronomy.OWN_SIGNS[planet]:
        return "own_sign"
    lord = astronomy.SIGN_RULERS[sign_name]
    if lord in FRIENDS[planet]:
        return "friendly_sign"
    if lord in ENEMIES[planet]:
        return "enemy_sign"
    return "neutral_sign"


def _combustion(planet, separation, retrograde):
    limit = astronomy.COMBUSTION_ORBS.get(planet)
    if limit is None:
        return None, None
    if retrograde:
        limit = RETROGRADE_COMBUSTION_ORBS.get(planet, limit)
    return separation <= limit, limit


def _strength(planet, longitude, exaltation, ascendant, midheaven, navamsha):
    if exaltation is None:
        return None
    weak_points = {
        "Sun": midheaven + 180, "Mars": midheaven + 180,
        "Moon": midheaven, "Venus": midheaven,
        "Mercury": ascendant + 180, "Jupiter": ascendant + 180,
        "Saturn": ascendant,
    }
    house_group = (house(longitude, sign(ascendant)) - 1) % 3
    preferred_parity = 1 if planet in ("Moon", "Venus") else 0
    odd_even_points = 15 * sum(
        index % 2 == preferred_parity for index in (sign(longitude), astronomy.SIGNS.index(navamsha))
    )
    decan = int(longitude % 30 // 10)
    return {
        "uchcha_virupas": round(_angular_distance(longitude, exaltation + 180) / 3, 4),
        "dig_virupas": round(_angular_distance(longitude, weak_points[planet]) / 3, 4),
        "naisargika_virupas": round(60 * (NATURAL_STRENGTH_ORDER.index(planet) + 1) / 7, 4),
        "kendradi_virupas": (60, 30, 15)[house_group],
        "ojhayugma_virupas": odd_even_points,
        "drekkana_virupas": 15 if decan == STRENGTH_DECANS[planet] else 0,
    }


def _planet_conditions(positions, speeds, natal, reference, ascendant, midheaven):
    sign_indexes = {p: sign(v) for p, v in positions.items()}
    aspects = {
        p: [(index + distance - 1) % 12
            for distance in astronomy._ASPECT_OFFSETS.get(p, (7,))]
        if p in EXALTATION_DEGREES else []
        for p, index in sign_indexes.items()
    }
    result = {}
    for planet, lon in positions.items():
        index, degree = sign_indexes[planet], lon % 30
        sign_name = astronomy.SIGNS[index]
        lord = astronomy.SIGN_RULERS[sign_name]
        own_signs = astronomy.OWN_SIGNS.get(planet, ())
        exaltation = astronomy.EXALTATION.get(planet)
        debilitation = astronomy.DEBILITATION.get(planet)
        peak = EXALTATION_DEGREES.get(planet)
        exaltation_point = 30 * astronomy.SIGNS.index(exaltation) + peak if exaltation else None
        speed = speeds[planet]
        retrograde = speed < 0
        motion = "stationary" if abs(speed) < 0.01 else ("retrograde" if retrograde else "direct")
        separation = _angular_distance(lon, positions["Sun"])
        combust, combustion_limit = _combustion(planet, separation, retrograde)
        baladi_index = int(degree // 6)
        if index % 2:
            baladi_index = 4 - baladi_index
        vargas = astronomy.all_vargas(lon)
        navamsha = vargas["D9 (Navamsha)"]["sign"]
        dasamsha = vargas["D10 (Dasamsa)"]["sign"]
        rays = [(target_sign, lon + 30 * (distance - 1))
                for target_sign, distance in zip(aspects[planet], astronomy._ASPECT_OFFSETS.get(planet, (7,)))]
        result[planet] = {
            "sign": sign_name, "longitude": lon, "degree": round(degree, 4),
            "degrees_to_sign_boundary": round(min(degree, 30 - degree), 4),
            "nakshatra": astronomy.nakshatra_details(lon),
            "navamsha": navamsha, "dasamsha": dasamsha, "vargottama": sign_name == navamsha,
            "baladi_avastha": BALADI_STATES[baladi_index] if exaltation else None,
            "from_reference": house(lon, reference),
            "from_natal_sign": house(lon, sign(natal[planet])),
            "condition": _sign_condition(planet, sign_name, degree),
            "speed_degrees_per_day": round(speed, 5), "motion": motion, "retrograde": retrograde,
            "sun_separation_degrees": round(separation, 4),
            "combust": combust, "combustion_limit_degrees": combustion_limit,
            "strength_components": _strength(planet, lon, exaltation_point, ascendant, midheaven, navamsha),
            "sign_lord": lord, "sign_lord_sign": astronomy.SIGNS[sign_indexes[lord]],
            "mutual_sign_exchange": lord != planet and astronomy.SIGN_RULERS[
                astronomy.SIGNS[sign_indexes[lord]]] == planet,
            "from_own_signs": {s: house(lon, astronomy.SIGNS.index(s)) for s in own_signs},
            "exaltation_sign": exaltation, "debilitation_sign": debilitation,
            "peak_degree": peak,
            "degrees_from_exaltation_point": (round(_angular_distance(lon, exaltation_point), 4)
                                              if exaltation_point is not None else None),
            "degrees_from_debilitation_point": (round(_angular_distance(lon, exaltation_point + 180), 4)
                                               if exaltation_point is not None else None),
            "from_exaltation_sign": house(lon, astronomy.SIGNS.index(exaltation)) if exaltation else None,
            "from_debilitation_sign": house(lon, astronomy.SIGNS.index(debilitation)) if debilitation else None,
            "same_sign": [p for p, s in sign_indexes.items() if p != planet and s == index],
            "nearby_planets": {p: round(_angular_distance(lon, v), 4) for p, v in positions.items()
                               if planet != p and _angular_distance(lon, v) <= 1},
            "aspect_houses": [(s - reference) % 12 + 1 for s in aspects[planet]],
            "aspects_planets": [p for p, s in sign_indexes.items() if s in aspects[planet]],
            "aspected_by": [p for p, signs in aspects.items() if index in signs],
            "aspects_natal_planets": [p for p, v in natal.items() if sign(v) in aspects[planet]],
            "natal_aspect_orbs": {p: round(_angular_distance(v, ray), 4) for p, v in natal.items()
                                  for target_sign, ray in rays if sign(v) == target_sign},
        }
    return result


def _periods(born, when, natal_moon):
    """Use the full birth nakshatra period and carry its elapsed part forward."""
    width = 360 / 27
    index = int(natal_moon / width) % 9
    years = astronomy.DASHA_YEARS
    elapsed = natal_moon % width / width * years[index]
    offset = ((when.astimezone(timezone.utc) - born.astimezone(timezone.utc))
              / timedelta(days=365.25) + elapsed) % 120
    length = 120
    active = {}
    for level in LEVELS:
        for step in range(9):
            candidate = (index + step) % 9
            span = length * years[candidate] / 120
            if offset < span or step == 8:
                active[level] = astronomy.DASHA_LORDS[candidate]
                index, length = candidate, span
                break
            offset -= span
    return active


def _positions(when, lat, lon):
    return astronomy.compute_chart(when.astimezone(timezone.utc).isoformat(), lat, lon)


def _snapshot_conditions(positions, jd, ascendant, longitude, natal, reference):
    speeds = {p: astronomy.planet_speed(p, jd) for p in positions}
    mc = astronomy.sidereal_longitude(astronomy._mc_tropical(jd, longitude), jd)
    return _planet_conditions(positions, speeds, natal, reference, ascendant, mc)


def _nadi_links(natal):
    """Record the sign relationships in Rao's introduction to Bhrigu Nandi Nadi."""
    anchors = {}
    for topic, planet in NADI_ANCHORS.items():
        longitude = natal[planet]
        anchor_sign = sign(longitude)
        lord = RULERS[anchor_sign]
        links = {h: [p for p in PLANETS if p != planet and house(natal[p], anchor_sign) == h]
                 for h in (1, 7, 12)}
        anchors[topic] = {
            "planet": planet, "sign": astronomy.SIGNS[anchor_sign], "sign_lord": lord,
            "same_sign": links[1], "seventh_sign": links[7], "twelfth_sign": links[12],
            "mutual_sign_exchange": lord != planet and RULERS[sign(natal[lord])] == planet,
        }
    return anchors


def _vedha(planet, transit, moon_sign):
    from_moon = house(transit[planet], moon_sign)
    obstruction = VEDHA.get(planet, {}).get(from_moon)
    blockers = [p for p in VEDHA if p in transit and p not in (planet, VEDHA_EXCEPTION.get(planet))
                and house(transit[p], moon_sign) == obstruction]
    return {"from_moon": from_moon, "vedha_house": obstruction, "vedha_blockers": blockers}


def _evidence(houses, planets, natal, transit, asc, reference, moon_sign, periods, bhinna,
              retrogrades=None, judgments=None, stable_periods=None):
    signs = [astronomy.SIGNS[(reference + h - 1) % 12] for h in houses]
    lords = {RULERS[(reference + h - 1) % 12] for h in houses}
    residents = {p for p, lon in natal.items() if house(lon, reference) in houses}
    links = _house_evidence(judgments, periods) if judgments else {}
    structural_levels = [level for level, rows in links.items()
                         if any(set(row["channels"]) - {"karaka"} for row in rows)]
    active = {level: p for level, p in periods.items()
              if p in lords | residents or level in structural_levels}
    if not active:
        return None
    broad_active = (active if stable_periods is None else
                    {level: p for level, p in active.items() if level in stable_periods})
    if not broad_active:
        return None

    # Rank contacts before sign-only indications. Use an explicit two-degree
    # conjunction threshold as a forecast setting, rather than a textual claim.
    moon_in_topic = house(transit["Moon"], reference) in houses
    contacts, occupants, aspectors, checks = [], [], [], []
    for planet in planets:
        lon = transit[planet]
        placed = house(lon, reference) in houses
        if placed:
            occupants.append(planet)
        if planet == "Moon":
            continue
        if placed:
            for target in sorted(residents):
                orb = _angular_distance(lon, natal[target])
                if orb <= 2:
                    contacts.append({"planet": planet, "natal_planet": target, "orb": round(orb, 2)})
        else:
            moving = {"name": planet, "sign": astronomy.SIGNS[sign(lon)]}
            if not (moon_in_topic and planet in broad_active.values() and planet in EXALTATION_DEGREES
                    and any(astronomy._aspects_sign(moving, s) for s in signs)):
                continue
            aspectors.append(planet)
        contributor = KAKSHA_LORDS[int(lon % 30 // 3.75)]
        contributor_sign = asc if contributor == "Ascendant" else sign(natal[contributor])
        separation = _angular_distance(lon, transit["Sun"])
        retrograde = retrogrades[planet] if retrogrades is not None else None
        combust, limit = _combustion(planet, separation, retrograde) if retrograde is not None else (None, None)
        checks.append({
            "planet": planet, **_vedha(planet, transit, moon_sign),
            "retrograde": retrograde, "sun_separation_degrees": round(separation, 4),
            "combust": combust, "combustion_limit_degrees": limit,
            "ashtakavarga": bhinna[planet][sign(lon)],
            "kaksha_lord": contributor,
            "kaksha_bindu": house(lon, contributor_sign) in astronomy.ASHTAKAVARGA_CONTRIBUTIONS[planet][contributor],
        })

    if contacts:
        trigger = "transit_contact"
    elif moon_in_topic and any(p != "Moon" for p in occupants):
        trigger = "moon_and_planet_in_topic"
    elif moon_in_topic and aspectors:
        trigger = "moon_and_active_lord_aspect"
    else:
        return None
    return {
        "trigger": trigger, "active_periods": active, "natal_lords": sorted(lords),
        "stable_active_periods": broad_active,
        "house_links": links,
        "karaka_agreement": sorted({row["house"] for level in (stable_periods or periods)
                                    for row in links.get(level, [])
                                    if "karaka" in row["channels"]
                                    and any(other["house"] == row["house"]
                                            and ("lord" in other["channels"] or "occupant" in other["channels"])
                                            for level in broad_active
                                            for other in links[level])}),
        "natal_occupants": sorted(residents), "transit_occupants": occupants,
        "aspecting_period_lords": aspectors,
        "moon_house_from_ascendant": house(transit["Moon"], asc),
        "moon_house_from_reference": house(transit["Moon"], reference),
        "moon_house_from_natal_moon": house(transit["Moon"], moon_sign),
        "moon_house_from_natal_mahadasha_lord": house(transit["Moon"], sign(natal[periods["mahadasha"]])),
        "contacts": sorted(contacts, key=lambda hit: hit["orb"]), "transit_checks": checks,
        "moon_vedha": _vedha("Moon", transit, moon_sign) if trigger != "transit_contact" else None,
    }


def _screen_day(day, seen):
    if not seen:
        return {"date": day.isoformat(), "status": "no_call", "topics": []}
    best_tier = min(rank[:-1] for rank, _ in seen.values())
    candidates = [name for name, (rank, _) in seen.items() if rank[:-1] == best_tier]
    if len(candidates) > 1:
        return {"date": day.isoformat(), "status": "competing_topics", "topics": candidates}
    evidence = seen[candidates[0]][1]
    contact = evidence["contacts"]
    checks = evidence["transit_checks"]
    if contact:
        checks = [check for check in checks if check["planet"] == contact[0]["planet"]]
    modifiers = []
    if (any(check["vedha_blockers"] for check in checks)
            or (evidence.get("moon_vedha") or {}).get("vedha_blockers")):
        modifiers.append("vedha")
    if any(check.get("combust") for check in checks):
        modifiers.append("combustion")
    return {"date": day.isoformat(), "status": "mixed" if modifiers else "traditional_indication",
            "topics": candidates, "modifiers": modifiers}


def _record_window(target, day, evidence):
    target["status"] = "traditional_indication"
    windows = target["windows"]
    if (windows and windows[-1]["end"] == (day - timedelta(days=1)).isoformat()
            and windows[-1]["samples"][-1]["trigger"] == evidence["trigger"]):
        windows[-1]["end"] = day.isoformat()
        windows[-1]["samples"].append(evidence)
    else:
        windows.append({"start": day.isoformat(), "end": day.isoformat(), "samples": [evidence]})


def forecast_indications(birth, born, chart, lat, lon, start: date, days, reference_house=1):
    """Return sampled windows and evidence. No event outcome is inferred."""
    if "@" in birth:
        zone = ZoneInfo(birth.rsplit("@", 1)[1].strip())
    else:
        original = datetime.fromisoformat(birth.strip().replace("Z", "+00:00"))
        zone = original.tzinfo or timezone.utc
    natal_planets = [p for p in chart["planets"] if p["name"] in PLANETS]
    natal = {p["name"]: p["sidereal_longitude"] for p in natal_planets}
    jd = astronomy.julian_day(born.astimezone(timezone.utc).isoformat())
    natal_moon = (astronomy._moon_longitude(jd) - astronomy.ayanamsa_lahiri(jd)) % 360
    asc, moon_sign = sign(chart["ascendant"]), sign(natal_moon)
    reference = (asc + reference_house - 1) % 12
    bhinna = chart["ashtakavarga"]["bhinna"]
    natal_conditions = _snapshot_conditions(natal, jd, chart["ascendant"], lon, natal, reference)
    _natal_context(natal, natal_conditions, asc)
    wars, complete_strength = planetary_strength(natal, natal_conditions, born, jd, lat, lon)
    natal_mc = astronomy.sidereal_longitude(astronomy._mc_tropical(jd, lon), jd)
    variants = _birth_variants(born.astimezone(zone), lat, lon)
    vargas = {code: _varga_chart(code, chart["ascendant"], natal) for code in VARGA_CODES}
    references = {"lagna": asc, "moon": moon_sign, "sun": sign(natal["Sun"])}
    stable_references = {
        "lagna": all(row["lagna"] == astronomy.SIGNS[asc] for row in variants),
        "moon": all(sign(row["moon_longitude"]) == moon_sign for row in variants),
        "sun": all(row["varga_planet_signs"]["D1"]["Sun"] == astronomy.SIGNS[references["sun"]]
                   for row in variants),
    }
    judgments_by_sign = {anchor: _house_judgments(natal, natal_conditions, anchor)
                         for anchor in {*references.values(), reference}}
    judgments = judgments_by_sign[reference]
    topics = {name: {"houses": houses, "status": "no_call", "windows": []}
              for name, (houses, _) in TOPICS.items()}
    houses = {}
    rules = dict(TOPICS)
    for number, (name, themes, significators) in HOUSE_TOPICS.items():
        sign_index = (reference + number - 1) % 12
        lord = RULERS[sign_index]
        houses[number] = {
            "number": number, "name": name, "themes": themes, "significators": significators,
            "sign": astronomy.SIGNS[sign_index], "lord": lord,
            "lord_natal_sign": astronomy.SIGNS[sign(natal[lord])],
            "lord_natal_house": house(natal[lord], reference),
            "lord_condition": natal_conditions[lord]["condition"],
            "natal_aspected_by": [p for p, facts in natal_conditions.items() if number in facts["aspect_houses"]],
            "natal_occupants": [p for p, v in natal.items() if sign(v) == sign_index],
            "natal_judgment": judgments[number],
            "bhava_bala": bhava_strength(natal, natal_conditions, chart["ascendant"], natal_mc,
                                         (number + reference_house - 2) % 12 + 1),
            "status": "no_call", "windows": [],
        }
        readers = significators if lord in significators else (*significators, lord)
        rules[number] = ((number,), readers)
    active_rules = rules if stable_references["lagna"] else {}
    snapshots, screening = [], []
    for offset in range(days):
        day = start + timedelta(days=offset)
        seen = {}
        comparison = {name: {} for name in references}
        for hour in (0, 6, 12, 18):
            when = datetime(day.year, day.month, day.day, hour, tzinfo=zone)
            if when < born:
                continue
            periods = _periods(born, when, natal_moon)
            sensitivity = _period_sensitivity(born, when, variants)
            stable_periods = {level: p for level, p in periods.items()
                              if level != "sukshma" and level in sensitivity["stable_levels"]}
            pairs = _period_pairs(periods, natal, natal_conditions, asc)
            sky = _positions(when, lat, lon)
            transit = {p["name"]: p["sidereal_longitude"] for p in sky["planets"] if p["name"] in PLANETS}
            retrogrades = {p["name"]: p["retrograde"] for p in sky["planets"] if p["name"] in PLANETS}
            if hour == 12:
                transit_jd = astronomy.julian_day(sky["datetime"])
                conditions = _snapshot_conditions(transit, transit_jd, sky["ascendant"], lon, natal, reference)
                transit_wars, transit_strength_complete = planetary_strength(
                    transit, conditions, when.astimezone(timezone.utc), transit_jd, lat, lon)
                snapshots.append({
                    "at": when.isoformat(), "periods": periods, "period_pairs": pairs,
                    "birth_time_sensitivity": sensitivity,
                    "period_planets": {
                        p: {"natal_house": house(natal[p], asc),
                            "houses_ruled": [h for h in range(1, 13) if RULERS[(asc + h - 1) % 12] == p],
                            "natal_house_from_mahadasha_lord": house(natal[p], sign(natal[periods["mahadasha"]])),
                            "strength_ratio": natal_conditions[p].get("shadbala", {}).get("strength_ratio"),
                            "neecha_bhanga": natal_conditions[p]["neecha_bhanga"]}
                        for p in periods.values()
                    },
                    "transits": {p: {"sign": astronomy.SIGNS[sign(v)],
                                     "from_ascendant": house(v, asc),
                                     "from_reference": house(v, reference),
                                     "from_moon": house(v, moon_sign)}
                                 for p, v in transit.items()},
                    "planet_conditions": conditions, "planetary_wars": transit_wars,
                    "strength_complete": transit_strength_complete,
                    "vedha": {p: _vedha(p, transit, moon_sign) for p in VEDHA},
                    "nadi_transits": {
                        "jupiter_from_natal_saturn": house(transit["Jupiter"], sign(natal["Saturn"])),
                        "saturn_from_natal_saturn": house(transit["Saturn"], sign(natal["Saturn"])),
                        "jupiter_in_natal_ketu_sign": sign(transit["Jupiter"]) == sign(natal["Ketu"]),
                    },
                })
            for key, (target_houses, planets) in active_rules.items():
                evidence = _evidence(target_houses, planets, natal, transit, asc, reference,
                                     moon_sign, periods, bhinna, retrogrades,
                                     [judgments[h] for h in target_houses], stable_periods)
                if not evidence:
                    continue
                evidence["at"] = when.isoformat()
                evidence["active_period_pairs"] = [
                    pair for pair in pairs if pair["outer_level"] in evidence["stable_active_periods"]
                    and pair["inner_level"] in evidence["stable_active_periods"]]
                division = (_division_evidence(key, vargas, variants, evidence["stable_active_periods"])
                            if reference_house == 1 else None)
                if division is not None:
                    evidence["divisional_check"] = division
                if key == "career" and reference_house == 1:
                    context = {}
                    for name, numbers in CAREER_CONTEXT.items():
                        detail = _house_evidence([judgments[h] for h in numbers], stable_periods)
                        context[name] = {
                            "houses": numbers,
                            "linked_periods": {
                                level: [row for row in rows if set(row["channels"]) - {"karaka"}]
                                for level, rows in detail.items()
                                if any(set(row["channels"]) - {"karaka"} for row in rows)
                            },
                            "transiting_moon_house": house(transit["Moon"], asc),
                        }
                    evidence["career_context"] = context
                primary = evidence["contacts"]
                tier = {"transit_contact": 0, "moon_and_planet_in_topic": 1,
                        "moon_and_active_lord_aspect": 2}[evidence["trigger"]]
                corroborated = bool(division and division["stable_ascendant_in_samples"]
                                    and division["structural_periods"])
                paired = any(pair["exchange"] or pair["same_sign"]
                             or pair["outer_aspects_inner"] or pair["inner_aspects_outer"]
                             for pair in evidence["active_period_pairs"])
                rank = (tier, -len(evidence["karaka_agreement"]), -int(corroborated), -int(paired),
                        primary[0]["orb"] if primary else 0)
                if key not in seen or rank < seen[key][0]:
                    seen[key] = rank, evidence
            for name, anchor in references.items():
                for key, (target_houses, planets) in TOPICS.items():
                    if key in comparison[name] or not stable_periods or not stable_references[name]:
                        continue
                    evidence = _evidence(target_houses, planets, natal, transit, asc, anchor,
                                         moon_sign, periods, bhinna, retrogrades,
                                         [judgments_by_sign[anchor][h] for h in target_houses], stable_periods)
                    if evidence:
                        comparison[name][key] = {"at": when.isoformat(), "trigger": evidence["trigger"]}

        screen = _screen_day(day, {key: hit for key, hit in seen.items() if key in topics})
        screen["reference_comparison"] = comparison
        screening.append(screen)
        for key, (_, evidence) in seen.items():
            target = topics[key] if key in topics else houses[key]
            _record_window(target, day, evidence)
    return {
        "tradition": "lahiri_whole_sign_vimshottari",
        "rule_profile": "4", "reference_house": reference_house,
        "reference_sign": astronomy.SIGNS[reference],
        "dasha_year_days": 365.25, "sample_hours": [0, 6, 12, 18],
        "conjunction_orb_degrees": 2, "timezone": str(zone),
        "natal_houses": {p: house(v, asc) for p, v in natal.items()},
        "natal_planet_conditions": natal_conditions,
        "natal_planetary_wars": wars,
        "natal_divisional_charts": vargas,
        "birth_time_samples": variants,
        "stable_references": stable_references,
        "remedies": {
            "gem_associations": GEMSTONES,
            "gem_traditions": ["strengthening", "propitiation"],
            "dana_tradition": "graha_shanti",
            "changes_strength_score": False,
            "changes_functional_role": False,
        },
        "strength_coverage": {
            "profile": "bphs_degree_based", "natal_complete": complete_strength,
            "calculated": ["uchcha", "dig", "naisargika", "kendradi", "ojhayugma", "drekkana",
                           "saptavargaja", "kala", "cheshta_bala", "drik_bala", "bhava_bala",
                           "ishta", "kashta"],
            "not_calculated": [] if complete_strength else ["sunrise_dependent_kala", "shadbala_total", "bhava_bala_total"],
            "unit": "virupas",
        },
        "sources": SOURCES, "topics": topics, "houses": list(houses.values()),
        "days": snapshots, "screening": screening,
        "nadi": {"source": "R. G. Rao, Bhrigu Nandi Nadi, introduction",
                 "anchors": _nadi_links(natal)},
    }
