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
| `kundali_forecast.py` | hard days ahead for a saved chart, with optional topic windows and rule evidence; `--outlook` delegates to the outlook tool |
| `kundali_outlook_cli.py` | one outlook across candidate birth times over a local date range |
| `kundali_verify.py` | compare frozen daily indications and a baseline with an outcome log |
| `panchang_times.py` | the day's timings (muhurtas, kaals) |

`astronomy.py` (positions, the chart) and `kundali_engine.py` (the grouped
actions) are the modules behind them; the `jyotish_*.py` files are the
classical-text rule sets.

`make install` puts them in `/usr/lib/jyotish-engine/`. Chrono Shell's
Kundali app is one client (it runs these tools; set `SHANI_KUNDALI_TOOL`,
`SHANI_KUNDALI_FORECAST_TOOL` and `SHANI_KUNDALI_PANCHANG_TOOL` to use a
checkout).

## Outlook across birth times

The outlook reads a date range with every candidate birth time, not one chart:

```sh
python3 jyotish/kundali_outlook_cli.py '1997-08-17T23:00@Asia/Kolkata' 17.04899 75.21771 2027-01-21 2027-06-30 --times 23:05,23:10
```

`--format json` returns stable data; markdown is the default. The report keeps
all four Vimshottari levels, all twelve houses and the ascendant, Moon and Sun
references. A topic is a shared indication only when every candidate time
qualifies; a call made for some times but not all is marked birth-time
dependent. Shared Jupiter–Saturn aspects and dasha runs use noon samples that
agree across the candidates. These remain traditional indications: agreement
measures stability of the reading, not the likelihood or outcome of an event.

## Traditional forecast rules

```sh
python3 jyotish/kundali_forecast.py '1990-01-01T12:00@Asia/Kolkata' 18.5204 73.8567 2027-01-21 14 --indications
```

`--indications` adds JSON for career, pay, home, relationships, travel,
worship, and care obligations.
Each topic either has sampled windows or reports `no_call`. The birth time's
named zone or UTC offset determines the local sampling times. Bare timestamps
use UTC. Each day uses four samples, with a noon snapshot for reference.
`--from-house=4` selects the fourth natal house as the reading's starting
point. Any natal house from 1 to 12 can be selected. The output retains the
native's ascendant and Moon references alongside houses from the selected
starting point. It uses the native's dasha and does not calculate a separate
person's birth chart.

The `houses` array always includes all twelve houses in order. Each house
lists its traditional name, life themes, planetary significators, sign, lord,
the lord's natal placement, and the natal occupants. It also gives sampled
indication windows or `no_call`. House windows use the natal ruler and
traditional significators to look for triggers. They stay separate from
the topic screen, where multiple houses may already contribute to one topic.
The themes are readable groupings of traditional house meanings; concepts
such as health and longevity are reference topics rather than forecasts
of medical outcomes or lifespan.
[BPHS, Judging the Houses](https://vedicpupil.in/library/books/brihat-parashara-hora-shastra/chapter-11) ·
[*Phaladeepika*, house significators and interpretation](https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/d/doc1621587.html)

Each house also gives its ruler's natal condition and the planets that
aspect it. `natal_planet_conditions` and each noon snapshot's
`planet_conditions` give the same checks for individual planets:
their sign ruler and its placement, mutual sign exchange, same-sign
companions, actual longitude and speed in degrees per day, and motion
direction. The display calls an absolute speed below 0.01 degrees per day
stationary; this is a reporting threshold. The combustion check gives the
shortest longitude separation from the Sun and the limit it used, including
12° for retrograde Mercury and 8° for retrograde Venus. It applies
[traditional visibility thresholds](https://www.siva.sh/surya-siddhanta/9/6-10)
to longitude separation as an astrological convention. It does not compute
heliacal visibility.

From each planet's position the view counts houses from each of its
own signs, its natal sign, and its exaltation and debilitation signs. The
degree-aware dignity uses the moolatrikona intervals in BPHS 3.51–54 and
reports separation from the exact exaltation and debilitation points,
distance to the nearest sign boundary, nakshatra and pada, Navamsha,
Dasamsha, and the five-state Baladi Avastha from six-degree bands.

The aspect fields use full whole-sign graha drishti. The seven classical
planets aspect the seventh sign from themselves. Mars also aspects the
fourth and eighth, Jupiter the fifth and ninth, and Saturn the third and
tenth. Rahu and Ketu appear as occupants and receive aspects. The profile
leaves their dignity and outgoing aspects unspecified. These condition
fields include the degree orb of each full sign aspect to a natal planet.
A list of planets within one degree reports the longitude separation.
The separate planetary-war results check only Mars,
Mercury, Jupiter, Venus, and Saturn. They use a one-degree longitude limit,
geocentric latitude for the northward winner, and Raman's disc-difference
transfer. Sun, Moon, and the nodes do not enter this calculation.

The seven grahas have six Shadbala components, a total in virupas, and a ratio
to the planet's traditional minimum. Sthana includes the seven Saptavargaja
placements, with the BPHS solar/lunar Hora in D2. Dig uses the actual
Ascendant and Midheaven. Kala uses local mean solar time for Nata-Unnata,
the lunar phase for Paksha, actual sunrise and sunset for Tribhaga and Horā,
the Kali-epoch 360/30-day convention for year and month lords, declination for
Ayana, and the northward-winner convention for Yuddha. Cheshta uses the
mean/true-longitude kendra method with the engine's orbital elements and
Ayana and Paksha for the luminaries. Drik uses forward degree aspects with
the Santhanam special additions. It weighs Mercury as adverse when joined by
a natural malefic and puts the Moon on the benefic side from bright tithi
eight through dark tithi seven. The modern declination and ephemeris
conventions can give values that differ from historical tables.

`bhava_bala` gives the lord's strength, directional component, and aspect
component at a Sripati house midpoint with whole-sign rulership. Iṣṭa and
Kaṣṭa use the square-root variant with Uchcha and Cheshta, bounded to 60
for that calculation. These values describe different chart factors from
functional lordship and do not determine the outcome or probability of an
event. If solar crossings are unavailable, as in polar day or night, the
engine returns the available components and null totals. The older strength
actions retain their original conventions.
[BPHS, planetary conditions](https://parashara.net/index.php?page=chapter3) ·
[BPHS, precise aspects and strengths](https://enjoylearningsanskrit.com/scriptures/parashara/chapter-27/) ·
[Raman, *Graha and Bhava Balas*](https://astrojyotish.info/pdf/graha-bhava-balas.pdf) ·
[Mokshology, Iṣṭa and Kaṣṭa formula](https://mokshology.com/learn/shadbala)

Rule profile 4 uses Lahiri whole-sign houses and the existing mean lunar
nodes. It computes the four Vimshottari levels from the elapsed portion of the
birth nakshatra, using a 365.25-day year and carrying precision through the
subdivisions. Each topic needs a stable period link through rulership, natal
occupation, or full natal aspect, plus a transit trigger. A kāraka alone
cannot open a window. The trigger is either a close conjunction of a
non-lunar planet with a natal occupant, or a Moon visit supported by another
planet occupying the topic house or an active lord aspecting it. The topic
definitions, two-degree threshold, and sampling cadence are engine choices.
They are recorded so the same rule can be tested later.

The recorded time and offsets of ±2 and ±5 minutes are reported. These are
probe points, not bounds on the quality of the recorded birth time.
Sūkṣma is reported at each probe and does not open a window. The screen
uses Lagna, Moon, and Sun comparisons only when the corresponding
natal sign agrees at all probe times. Each noon snapshot shows the six nested daśā pairs with the houses counted from
each other, their natal aspects, conjunction by sign, and classified exchanges.
Natal conditions record both functional classifications, the occupied house,
houses owned, dispositor, D9 dignity, and individual nīcha-bhaṅga conditions.
Nīcha-bhaṅga leaves the natal dignity visible.

The natal divisional charts show all sixteen standard vargas. Selected
topics use divisional house checks, including D10 for career, D9 for
partnership, D4 for home, D12 in the ninth-house parent context, and the
solar/lunar Hora for wealth. The engine uses a divisional link for ranking
only when that ascendant and the active planet's divisional sign agree
across the birth-time samples. The two-sign Hora is reported as a placement.
Derived-house readings keep the native's divisional charts visible and
use only natal Lagna readings for divisional corroboration.
Career windows also show the running periods' links to pay, work location,
contracts, shared resources, and independent work. Those are house links
and give no employer or role identity.

Within a trigger tier, the screen checks house and kāraka agreement,
stable divisional support, and relationships between active periods, in
that order. Daily `reference_comparison` gives the first sampled trigger
for each topic independently from Lagna, Moon, and Sun. The main screen
uses Lagna or the requested derived house. Gem associations and dāna are
documented as remedy traditions with no adjustment to strength or
functional role.
[Phaladeepika, nīcha-bhaṅga](https://www.siva.sh/phaladeepika/7/26-30) ·
[BPHS, divisional topics](https://www.santkosh.com/library/books/brihat-parashara-hora-shastra/chapter-7) ·
[Phaladeepika, gem associations](https://www.siva.sh/phaladeepika/2/26-30) ·
[Phaladeepika, propitiation](https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/d/doc1621598.html)

- [*Phaladeepika*, chapter 15](https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/d/doc1621587.html)
  describes the house, its lord, its significator, and derived houses.
  [B. V. Raman, *Hindu Predictive Astrology*, chapter XXIV](https://www.academia.edu/37324061/Full_text_of_Hindu_Predictive_Astrology_BV_Raman_)
  also weighs ownership, occupation, aspects, strength, and circumstances.
- [*Brihat Parashara Hora Shastra*, Antardasha Calculation](https://vedicpupil.in/library/books/brihat-parashara-hora-shastra/chapter-51)
  gives the proportional subdivisions. [*Phaladeepika*, chapter 20](https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/d/doc1621592.html)
  also weighs natal strength and the active planet's transit. The snapshots
  give the period planets' natal houses, rulerships, and house counted from
  the mahadasha lord. Topic evidence includes the transiting Moon's house
  from the natal mahadasha lord as well as from the natal Moon.
- [*Phaladeepika*, chapter 23](https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/d/doc1621595.html)
  and [26](https://www.wisdomlib.org/hinduism/book/phaladeepika-by-mantreswara-text-and-translation/d/doc1621598.html)
  describe Ashtakavarga, the eight divisions of a sign called Kakshas, and
  Vedha. The mode reports the transiting planet's own Ashtakavarga and Kaksha
  contribution, and checks Moon-relative Vedha for the seven grahas with
  the Sun–Saturn and Moon–Mercury exceptions. Window selection uses the
  house, dasha, and trigger rules above.
  At the top trigger tier, the daily screen reports competing topics
  together. A unique top topic is marked mixed if its selected evidence
  has a Vedha blocker or a combust trigger planet. These markers describe
  the rule evidence. Ashtakavarga remains supporting evidence because the
  engine has no calibrated score.

The care topic is a broad symbolic category for the sixth and twelfth houses.

The optional output also has a separate `nadi` view drawn from [R. G. Rao's
introduction to *Bhrigu Nandi Nadi*](https://astrofoxx.wordpress.com/wp-content/uploads/2018/11/bhrigu-nandi-nadi.pdf#page=3).
It shows sign lords, same-sign planets, seventh and twelfth sign links, and
mutual sign exchanges for Saturn (work), Venus (partnership), and Mercury
(education). Daily snapshots give the transit position of Jupiter and
Saturn relative to natal Saturn and whether Jupiter is in natal Ketu's sign.
These fields do not score or extend the Vimshottari windows.

Other approaches have distinct inputs and procedures:

- [*Deva Keralam*, Santhanam introduction and tables](https://www.ebharatisampat.in/pdfs/ebharati-pdf-1619069622Deva-Keralam-of-Achyuta-Santhanam-Vol-1.pdf#page=4)
  uses 150 fine divisions of a sign in the editor's tabulation, with different
  orders for movable, fixed, and dual signs. Ascendant divisions can change
  within the uncertainty of a recorded birth time.
- [*Jaimini Sutra*](https://sanskrit.nic.in/DigitalBook/J/Jaiminisutram.pdf)
  uses sign aspects, variable significators, and sign periods.
- [*Hayanaratna*](https://wellcomecollection.org/works/xtr24m57)
  sets out Tājika annual revolutions, year rulers, and their own period systems.
- [K. S. Krishnamurti's *Horary Astrology*](https://storage.yandexcloud.net/j108/library/3sf9ydin/K.S._Krishnamurti_-_Horary_Astrology_Krishnamurti_Padhdhati_Advanced_Stellar_System.pdf#page=77)
  illustrates cusp sub-lords, constellation lords, and question-time rules.

The optional mode treats these as separate traditions. It implements only
the Rao sign relationships listed above alongside its natal forecast rules.

For an annual reading, [*Hāyanaratna* on the ruler of the year](https://www.wisdomlib.org/hinduism/book/hayanaratna-the-jewel-of-annual-astrology/d/doc1500936.html)
weighs candidates using claims to rulership, aspects, and strength.
The existing `varshaphal` result labels the ruler of the returned Sun's
sign as `year_lord`. That field is a simplified convention. The annual
selection in *Hāyanaratna* also compares natal, annual, and period-time
strength and describes several ways to select periods. The current
`kplords` action computes its Placidus cusps and their lords with Lahiri
positions. It reports the KP ayanamsa separately. A KP test should specify
the ayanamsa, chart type, and cusp convention before examining outcomes.
[Tājika period results](https://www.wisdomlib.org/hinduism/book/hayanaratna-the-jewel-of-annual-astrology/d/doc1500971.html) ·
[Tājika selection of period systems](https://www.wisdomlib.org/hinduism/book/hayanaratna-the-jewel-of-annual-astrology/d/doc1500991.html)

To evaluate accuracy, freeze the rule profile and record the event, person,
date window, and criteria for a match before the outcome. Keep misses and
no-calls. Evaluate the next run on new dates and compare it with an
equal-length, matched-day baseline that uses no chart inputs. Report
coverage and the hit rate among calls together, so that either frequent
warnings or frequent abstentions remain visible. Keep past examples used to
refine the method outside its test results. This follows the general
holdout and rolling-origin principles in [Tashman's forecast verification
review](https://www.sciencedirect.com/science/article/pii/S0169207000000650).
The output gives traditional indications. Sample times indicate when the
rule was observed.

To score a frozen JSON run, save one row per date in both the observation
and baseline files. Each file is an array of rows such as
`{"date":"2027-01-21","topics":["career"]}`. Use an empty topics array for
days with no observed event or no baseline call. Define what counts as an
event and save the forecast and baseline before recording outcomes. The
verifier requires matched dates and reports coverage, topic precision and
recall, false alarms, missed event days, and reference-trigger scores.

```sh
python3 jyotish/kundali_verify.py frozen_forecast.json observations.json baseline.json
```

## Test

```sh
make check
```

History: this was `bridge/` in shani-shell until 2026-12-03; the engine's
commits came along with it.
