# Skaut

A scouting system for the Polish football league. It rates players, estimates who could be signed and for how much, and explains every suggestion. Claims that did not survive a test on later data are shown as rejected.

**[Open the live demo](https://petercode-cmd.github.io/skaut/)** (nothing to install)

The interface is in Polish. Everything you see here is a **made-up league**: the clubs, players and results are simulated, because I can't share the data I use privately.

![Search in plain Polish](docs/img/search.jpg)

*"Left-footed centre-back up to 24, good on the ball, up to 3m". The sentence becomes filters you can edit.*

## Try it

The [live demo](https://petercode-cmd.github.io/skaut/) has no server behind it. Pages load as ready files, and the first search starts the real Python code inside your browser ([Pyodide](https://pyodide.org)). That takes a few seconds once, then answers are instant. Notes you write stay in your browser.

To run it locally:

```bash
git clone https://github.com/PeterCode-cmd/skaut.git && cd skaut
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m demo        # then open http://127.0.0.1:8770
```

Built and tested on Python 3.14. The first run takes about five minutes: it simulates seven seasons, then runs the full engine on them. After that it starts right away.

## What it does

- **Search by sentence.** Type what a scout would say. Words it doesn't understand are named, not silently ignored.
- **Player level with an honest range.** Ratings are cleaned of opponent strength and of how good the player's own team is, then compared within the position.
- **Suggestions for a club.** For each position: how likely the player is to play *in this club*, whether a club like this can realistically get them, what similar players cost, and what to watch out for.
- **League strength.** How many goals per game separate two leagues, from squad values and European cup results.
- **Research page.** Short findings with sample sizes, next to popular beliefs that the data did not support.

![Why this player](docs/img/candidate.jpg)

![Player profile](docs/img/profile.jpg)

## Does it actually work?

These numbers come from the private version: about 45,000 real matches from 30 leagues. Every model is trained on the past and scored on a later period. Your demo will show different numbers, and they say nothing about real football.

| Question | Test cases | Simple baseline | This model |
|---|---|---|---|
| How will the player's market value change in a year? (correlation) | 7,012 | 0.34 (age and trend) | **0.55** |
| How well will they be rated next year? (correlation) | 7,612 | 0.42 (last year's rating) | **0.50** |
| Could an Ekstraklasa club sign them? (AUC) | 5,080 | 0.74 (price alone) | **0.78** |
| Same, only players near the limit (AUC) | 2,010 | 0.54 (price alone) | **0.66** |
| What will the fee be? (mean error, log scale) | 789 | 0.71 (market value) | **0.65** |
| Will they play at least half the minutes after a transfer? (AUC) | 8,096 | 0.50 (coin flip) | **0.67** |

Where it is weak: for moves into the Ekstraklasa itself the minutes model gets 0.62 on 229 transfers, so it is a hint and not a verdict. Fees are hard: the average miss is a factor of about 1.9, so the app shows a range. The range is meant to catch half of real fees and it caught 48%. Goalkeepers are not rated at all, because their numbers barely repeat from one year to the next.

### What I tried and threw away

- **A transfer simulator** ("what happens to the team if they sign X"). It improved predictions by 0.0004, which is nothing.
- **Recent form.** The last eight games added nothing beyond the whole year, so form is only shown as a description.
- **Matching a player's style to the club's.** No link with minutes or ratings after the move on 8,494 transfers.
- **"A compatriot in the squad helps a newcomer."** 56% against 33% in the Ekstraklasa looks great. Across all leagues it shrinks to 44% against 41%.

The most common trap was survivorship. Profiles and injury histories exist mostly for players who are still playing, so a missing record quietly tells you the future.

## The demo is a simulation, not fake numbers

`demo/generuj.py` builds 12 leagues, 194 clubs and almost 7,000 players. Everyone has a hidden ability, gets older, picks up injuries and changes clubs. A match is a list of shots, some of which go in. The engine never sees the hidden ability. It has to work it out from matches, values and transfers, like it does with real data.

That makes the demo a test as well: the engine has to recover the true strength order of the leagues, which it does with a rank correlation of 0.92.

![League strength recovered from the simulation](docs/img/leagues.jpg)

## How it is built

| Folder | What is inside |
|---|---|
| `engine/` | 23 steps from raw tables to models and JSON: league strength, clean ratings, snapshots, value, minutes, reach, fees, club needs |
| `scout/` | FastAPI server, the sentence parser, and a frontend in plain JavaScript with no build step |
| `demo/` | the simulated league, and `demo/strona/`, which turns the app into a static site |
| `tests/` | run on the demo in CI, including colour contrast of all 756 theme variants |

- **No fixed dates.** "Today" is the day after the last match in the data (`engine/czas.py`), so seasons and test windows move on their own. A test fails if anyone hard-codes a date.
- **Safe refresh.** `python -m engine.odswiez` computes everything on the side, runs the tests and compares model quality. It replaces the current version only if nothing got worse, and it can be rolled back.
- Code comments and names are in Polish. Python is formatted with Black, the frontend with Prettier.

## Data

The repository contains no real data, photos or collection scripts. Match statistics and market values belong to their providers.
