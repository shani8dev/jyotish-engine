from kundali_transit_overlap import shared_aspects


def test_shared_full_aspects_include_three_distinct_reference_houses():
    transits = {"Jupiter": {"sign": "Cancer"}, "Saturn": {"sign": "Aries"}}
    references = {"lagna": "Aries", "moon": "Capricorn", "sun": "Leo"}
    periods = {"mahadasha": "Jupiter", "antardasha": "Saturn"}
    assert shared_aspects(transits, references, periods) == [{
        "sign": "Capricorn", "jupiter_sign": "Cancer", "saturn_sign": "Aries",
        "jupiter_aspect": 7, "saturn_aspect": 10,
        "houses": {"lagna": 10, "moon": 1, "sun": 6}, "both_period_lords": True,
    }]


def test_occupation_and_one_planets_aspect_do_not_make_a_shared_aspect():
    transits = {"Jupiter": {"sign": "Cancer"}, "Saturn": {"sign": "Pisces"}}
    assert shared_aspects(transits, {}, {}) == []


def test_multiple_targets_and_period_lord_match():
    transits = {"Jupiter": {"sign": "Aquarius"}, "Saturn": {"sign": "Aries"}}
    periods = {"mahadasha": "Saturn", "antardasha": "Jupiter"}
    rows = shared_aspects(transits, {}, periods)
    assert [r["sign"] for r in rows] == ["Gemini", "Libra"]
    assert all(r["both_period_lords"] for r in rows)

    periods = {"mahadasha": "Saturn", "antardasha": "Saturn", "pratyantardasha": "Jupiter"}
    assert all(not r["both_period_lords"] for r in shared_aspects(transits, {}, periods))
