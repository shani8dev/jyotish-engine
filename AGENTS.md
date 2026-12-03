# Agent instructions: jyotish-engine

Read `README.md` first.

- **Every calculation stays.** Never remove one because no UI shows it yet;
  add the UI in the client instead. A past cleanup removed about 40 as
  "unused" and they had to be restored.
- **Accuracy is measured, not argued.** `tests/test_kundali_positions.py`
  compares against JPL Horizons and Swiss Ephemeris. A change to positions,
  the ascendant, time zones or retrograde motion must keep it green, and a new
  reference goes into `tests/data/`.
- **Standard library only**, no third-party modules: the tools run on any
  machine with Python.
- **Data out, words in the UI.** Tools return stable keys; the wording a
  person reads belongs to the client. Where a text is returned, call it a
  traditional indication, never a prediction.
- The modules import each other by bare name because they run as scripts;
  `tests/conftest.py` puts `jyotish/` on the path.
- Verify by running: `make check`. For the app, run Chrono Shell's
  `sh dev/check.sh shell=kundali` with this checkout beside it.
