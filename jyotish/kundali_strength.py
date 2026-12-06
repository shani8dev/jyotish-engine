"""Degree-based BPHS strength profile for the traditional forecast."""

from datetime import timedelta
from itertools import combinations
import math

import astronomy
import panchang_times
from jyotish_uttara import ENEMIES, FRIENDS


GRAHAS = ("Sun", "Moon", "Mars", "Mercury", "Jupiter", "Venus", "Saturn")
DIAMETERS = {"Mars": 9.4, "Mercury": 6.6, "Jupiter": 190.4, "Venus": 16.6, "Saturn": 158.0}
MINIMUM = dict(zip(GRAHAS, (390, 360, 300, 420, 390, 330, 300)))
SAPTA_VARGAS = ("D1", "D2", "D3", "D7", "D9", "D12", "D30")
SPECIAL_ASPECTS = {"Saturn": ((60, 270), 45), "Mars": ((90, 210), 15),
                   "Jupiter": ((120, 240), 30)}


def _arc(first, second):
    return abs((first - second + 180) % 360 - 180)


def _sign(longitude):
    return int(longitude % 360 // 30)


def division_longitude(longitude, code):
    if code != "D2":
        return astronomy.varga_longitude(longitude, code)
    # BPHS solar/lunar Hora, independent of the legacy Udayashakti variant.
    first_half = longitude % 30 < 15
    solar = first_half == (_sign(longitude) % 2 == 0)
    return (120 if solar else 90) + 2 * (longitude % 15)


def _saptavargaja(planet, positions, dignity):
    result = {}
    for code in SAPTA_VARGAS:
        longitude = division_longitude(positions[planet], code)
        ruler = astronomy.SIGN_RULERS[astronomy.SIGNS[_sign(longitude)]]
        if code == "D1" and dignity == "moolatrikona":
            result[code] = 45
        elif ruler == planet:
            result[code] = 30
        else:
            temporary = 1 if (_sign(positions[ruler]) - _sign(positions[planet])) % 12 in (1, 2, 3, 9, 10, 11) else -1
            natural = int(ruler in FRIENDS[planet]) - int(ruler in ENEMIES[planet])
            result[code] = (2, 4, 10, 15, 20)[temporary + natural + 2]
    return result


def aspect_virupas(planet, source, target):
    """Forward arc and the Santhanam edition's special aspect additions."""
    angle = (target - source) % 360
    points = ((0, 0), (30, 0), (60, 15), (90, 45), (120, 30),
              (150, 0), (180, 60), (300, 0), (360, 0))
    for (left, low), (right, high) in zip(points, points[1:]):
        if left <= angle < right:
            base = low + (high - low) * (angle - left) / (right - left)
            break
    starts, bonus = SPECIAL_ASPECTS.get(planet, ((), 0))
    return min(60, base + bonus * any(start <= angle < start + 30 for start in starts))


def _aspect_context(positions):
    phase = (positions["Moon"] - positions["Sun"]) % 360
    malefics = {"Sun", "Mars", "Saturn", "Rahu", "Ketu"}
    if not 84 <= phase < 264:
        malefics.add("Moon")
    if any(_sign(positions[p]) == _sign(positions["Mercury"]) for p in malefics):
        malefics.add("Mercury")
    return malefics


def _aspect_balance(positions, malefics, target, omit=None):
    # BPHS 27.19 gives Jupiter and Mercury their own weighting.
    return {p: aspect_virupas(p, positions[p], target)
            * (-0.25 if p in malefics else 1 if p in ("Jupiter", "Mercury") else 0.25)
            for p in GRAHAS if p != omit}


def _solar_time(moment, jd, latitude, longitude):
    crosses = panchang_times._crossings(moment - timedelta(hours=30), moment + timedelta(hours=30),
                                       latitude, longitude, panchang_times.SUN_H0, "sun")
    previous = [(at, kind) for at, kind in crosses if at <= moment]
    following = [(at, kind) for at, kind in crosses if at > moment]
    rises = [at for at, kind in previous if kind == "rise"]
    if not (previous and following and rises and previous[-1][1] != following[0][1]):
        return None
    begin, kind = previous[-1]
    fraction = (moment - begin) / (following[0][0] - begin)
    day = kind == "rise"
    weekday = (rises[-1] + timedelta(hours=longitude / 15)).weekday()
    weekday_index = (weekday + 1) % 7
    day_lord = GRAHAS[weekday_index]
    hora = (min(int(fraction * 12), 11) + (0 if day else 12) + panchang_times._CHALDEAN.index(day_lord)) % 7
    # Count 360-day years and 30-day months from the Kali epoch, with
    # weekday phase aligned to the observed local sunrise day.
    elapsed = math.floor(jd - (moment - rises[-1]).total_seconds() / 86400 + 0.5 + longitude / 360) - 588466
    return {
        "tribhaga": (("Mercury", "Sun", "Saturn") if day else ("Moon", "Venus", "Mars"))[min(int(fraction * 3), 2)],
        "year": GRAHAS[(weekday_index - elapsed % 360) % 7],
        "month": GRAHAS[(weekday_index - elapsed % 30) % 7],
        "day": day_lord,
        "hora": panchang_times._CHALDEAN[hora],
    }


def _planet_latitude(planet, jd):
    century = (jd - 2451545.0) / 36525
    earth = astronomy._heliocentric("earth", century)
    position = astronomy._heliocentric(planet.lower(), century)
    distance = math.dist(earth, position)
    apparent = astronomy._heliocentric(planet.lower(), century - distance * 0.0057755183 / 36525)
    x, y, z = (p - e for p, e in zip(apparent, earth))
    return math.degrees(math.atan2(z, math.hypot(x, y)))


def _ayana(planet, longitude, jd, latitude):
    obliquity = math.radians(astronomy._obliquity(jd))
    tropical = math.radians(longitude + astronomy.ayanamsa_lahiri(jd))
    beta = math.radians(latitude)
    declination = math.degrees(math.asin(math.sin(beta) * math.cos(obliquity)
                                        + math.cos(beta) * math.sin(obliquity) * math.sin(tropical)))
    preferred = (-declination if planet in ("Moon", "Saturn")
                 else abs(declination) if planet == "Mercury" else declination)
    return min(60, max(0, (24 + preferred) * 1.25))


def _cheshta(planet, true_sidereal, jd, ayana, paksha):
    if planet == "Sun":
        return ayana
    if planet == "Moon":
        return paksha
    century = (jd - 2451545.0) / 36525
    base, rate = astronomy._ELEMENTS[planet.lower()]
    mean_planet = base[3] + rate[3] * century + (5028.796195 * century + 1.1054348 * century**2) / 3600
    mean_sun = 280.46646 + 36000.76983 * century + 0.0003032 * century**2
    mean, sighrocca = (mean_sun, mean_planet) if planet in ("Mercury", "Venus") else (mean_planet, mean_sun)
    true = true_sidereal + astronomy.ayanamsa_lahiri(jd)
    # Use the nearest representation before averaging across the zodiac seam.
    midpoint = mean + ((true - mean + 180) % 360 - 180) / 2
    return _arc(sighrocca, midpoint) / 3


def planetary_strength(positions, conditions, moment, jd, lat, lon):
    kalas = _solar_time(moment, jd, lat, lon)
    daylight = 60 - 5 * abs((24 * (jd + 0.5) + lon / 15) % 24 - 12)
    moon_phase = _arc(positions["Sun"], positions["Moon"]) / 3
    malefics = _aspect_context(positions)
    latitudes = {p: _planet_latitude(p, jd) for p in DIAMETERS}
    latitudes.update(Sun=0.0, Moon=panchang_times._moon_latitude(jd))
    rows = {}
    for p in GRAHAS:
        row = conditions[p]
        components = row["strength_components"]
        vargas = _saptavargaja(p, positions, row["condition"])
        sthana = sum(vargas.values()) + sum(
            components[f"{name}_virupas"] for name in ("uchcha", "kendradi", "ojhayugma", "drekkana"))
        nata = 60 if p == "Mercury" else 60 - daylight if p in ("Moon", "Mars", "Saturn") else daylight
        paksha = moon_phase * 2 if p == "Moon" else 60 - moon_phase if p in malefics else moon_phase
        ayana = _ayana(p, positions[p], jd, latitudes[p])
        kala = {"nata_unnata": nata, "paksha": paksha, "ayana": ayana * (2 if p == "Sun" else 1)}
        if kalas is not None:
            kala.update({key: points * (p == kalas[key] or (key == "tribhaga" and p == "Jupiter"))
                         for key, points in (("tribhaga", 60), ("year", 15), ("month", 30),
                                             ("day", 45), ("hora", 60))})
        aspects = _aspect_balance(positions, malefics, positions[p], p)
        cheshta = _cheshta(p, positions[p], jd, kala["ayana"], paksha)
        rows[p] = {"sthana": sthana, "dig": components["dig_virupas"], "cheshta": cheshta,
                   "naisargika": components["naisargika_virupas"], "drik": sum(aspects.values()),
                   "kala_components": kala, "saptavargaja": vargas, "incoming_aspects": aspects}
    wars = []
    for first, second in combinations(DIAMETERS, 2):
        distance = _arc(positions[first], positions[second])
        if distance > 1:
            continue
        winner, loser = sorted((first, second), key=latitudes.get, reverse=True)
        war = {"planets": [first, second], "separation_degrees": round(distance, 6),
               "latitude_degrees": {p: round(latitudes[p], 6) for p in (first, second)},
               "northern_planet": winner if latitudes[winner] != latitudes[loser] else None}
        if kalas is not None:
            totals = [rows[p]["sthana"] + rows[p]["dig"] + sum(
                value for key, value in rows[p]["kala_components"].items() if key not in ("ayana", "yuddha"))
                      for p in (winner, loser)]
            transfer = (abs(totals[0] - totals[1]) / abs(DIAMETERS[winner] - DIAMETERS[loser])
                        if war["northern_planet"] else 0)
            war["transfer_virupas"] = round(transfer, 4)
            for p, amount in ((winner, transfer), (loser, -transfer)):
                detail = rows[p]["kala_components"]
                detail["yuddha"] = detail.get("yuddha", 0) + amount
        wars.append(war)
    for p, row in rows.items():
        row["kala_components"].setdefault("yuddha", 0 if kalas is not None else None)
        row["kala"] = sum(row["kala_components"].values()) if kalas is not None else None
        total = (sum(row[key] for key in ("sthana", "dig", "kala", "cheshta", "naisargika", "drik"))
                 if kalas is not None else None)
        row["total_virupas"] = total
        row["minimum_virupas"] = MINIMUM[p]
        row["strength_ratio"] = total / MINIMUM[p] if total is not None else None
        uchcha = conditions[p]["strength_components"]["uchcha_virupas"]
        motion = min(60, row["cheshta"])
        row["ishta"] = math.sqrt(uchcha * motion)
        row["kashta"] = math.sqrt((60 - uchcha) * (60 - motion))
        conditions[p]["shadbala"] = {key: round(value, 4) if isinstance(value, float) else value
                                      for key, value in row.items()}
    return wars, kalas is not None


def bhava_strength(positions, conditions, ascendant, midheaven, number):
    # Sripati cusp middles for strength, with whole-sign natal rulership.
    angles = (ascendant, midheaven + 180, ascendant + 180, midheaven)
    quadrant, third = divmod(number - 1, 3)
    start, end = angles[quadrant], angles[(quadrant + 1) % 4]
    middle = (start + (end - start) % 360 * third / 3) % 360
    house_sign = (_sign(ascendant) + number - 1) % 12
    lord = astronomy.SIGN_RULERS[astronomy.SIGNS[house_sign]]
    index = _sign(middle)
    first_half = middle % 30 < 15
    if index in (2, 5, 6, 10) or (index == 8 and first_half):
        weak = ascendant + 180
    elif (index in (0, 1, 4) or (index == 8 and not first_half)
          or (index == 9 and first_half)):
        weak = midheaven + 180
    elif index in (3, 11, 9):
        weak = midheaven
    else:
        weak = ascendant
    dig = _arc(middle, weak) / 3
    aspect = sum(_aspect_balance(positions, _aspect_context(positions), middle).values())
    lord_strength = conditions[lord]["shadbala"]["total_virupas"]
    return {"middle_longitude": round(middle, 4), "lord": lord, "lord_virupas": lord_strength,
            "direction_virupas": round(dig, 4), "aspect_virupas": round(aspect, 4),
            "total_virupas": round(lord_strength + dig + aspect, 4) if lord_strength is not None else None}
