# jyotish-engine

A Vedic astrology (jyotish) engine in plain Python, standard library only:
planetary positions, the birth chart (kundali), panchang and its timings,
dashas, divisional charts, yogas and doshas from the classical texts (BPHS,
Phaladeepika, Uttara Kalamrita, Tajika, KP, Lal Kitab), matching, varshaphal
and forecasts.

Positions are tested against stored JPL Horizons and Swiss Ephemeris
references (`tests/test_kundali_positions.py`, `tests/data/`).

<img src="docs/screenshots/kundali-panel.webp" alt="A birth chart in Chrono Shell's Kundali panel" width="720">

*A chart drawn by Chrono Shell's Kundali panel, which runs on this engine
(captured in the shell's dev harness).*

## Use

Each tool takes arguments and prints JSON (`python3 <tool> ...`), so any UI
can call it:

| Tool | What it answers |
|---|---|
| `kundali.py` | panchang, birth chart, sections, data and matching; every named calculation through `run <action> ...` |
| `kundali_forecast.py` | hard days ahead for a saved chart |
| `panchang_times.py` | the day's timings (muhurtas, kaals) |

`astronomy.py` (positions, the chart) and `kundali_engine.py` (the grouped
actions) are the modules behind them; the `jyotish_*.py` files are the
classical-text rule sets.

`make install` puts them in `/usr/lib/jyotish-engine/`. Chrono Shell's
Kundali app is one client (it runs these tools; set `SHANI_KUNDALI_TOOL`,
`SHANI_KUNDALI_FORECAST_TOOL` and `SHANI_KUNDALI_PANCHANG_TOOL` to use a
checkout).

## Test

```sh
make check
```

History: this was `bridge/` in shani-shell until 2026-12-03; the engine's
commits came along with it.
