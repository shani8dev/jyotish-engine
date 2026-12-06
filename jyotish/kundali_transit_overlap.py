"""Common full whole-sign aspects of transiting Jupiter and Saturn."""

import astronomy


def shared_aspects(transits: dict, references: dict, periods: dict) -> list[dict]:
    """Return target signs and their houses for the supplied natal references.

    `transits` and `periods` use the daily indications snapshot format.
    `references` maps the available reference names to natal sign names.
    """
    jupiter = transits["Jupiter"]["sign"]
    saturn = transits["Saturn"]["sign"]
    both_period_lords = {periods.get("mahadasha"), periods.get("antardasha")} == {"Jupiter", "Saturn"}
    rows = []
    for sign in astronomy.SIGNS:
        jupiter_aspect = astronomy._sign_house(sign, jupiter)
        saturn_aspect = astronomy._sign_house(sign, saturn)
        if (jupiter_aspect in astronomy._ASPECT_OFFSETS["Jupiter"]
                and saturn_aspect in astronomy._ASPECT_OFFSETS["Saturn"]):
            rows.append({
                "sign": sign, "jupiter_sign": jupiter, "saturn_sign": saturn,
                "jupiter_aspect": jupiter_aspect, "saturn_aspect": saturn_aspect,
                "houses": {name: astronomy._sign_house(sign, start) for name, start in references.items()},
                "both_period_lords": both_period_lords,
            })
    return rows
