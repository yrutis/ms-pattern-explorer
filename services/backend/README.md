# Backend

Flask API that prepares the data for the views: aggregation to the chosen time
granularity, sequences, the self-organizing map (MiniSom), the similar-pattern
search and the pixel chart.

## Tech stack

- Python 3.12, Flask 3 with Flask-RESTX and Flask-CORS
- pandas and NumPy for aggregation, sequences and normalization
- SciPy for the synthetic data
- MiniSom for the self-organizing map
- SQLAlchemy and psycopg2, only with `DATA_SOURCE=postgres`

## Setup

```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py run --port 5001
```

Port 5001, because macOS often uses port 5000 for AirPlay. The frontend expects
the backend at `http://127.0.0.1:5001`.

## Configuration

| Variable | Default | Meaning |
|---|---|---|
| `DATA_SOURCE` | `mock` | `mock` for synthetic data, `postgres` for a database |
| `DATABASE_URL` | – | needed for `postgres`, e.g. `postgresql://user:password@localhost:5432/ms_pattern_explorer` |

The tables are described in [docs/data-format.md](../../docs/data-format.md).
Default parameters of the views are in [`config.json`](config.json).

## Synthetic data

[`src/mock/generator.py`](src/mock/generator.py) creates heart rate and steps per
minute for eight fictional people from 1 March to 31 May 2024, and hourly
weather. The same seed always gives the same data. To write it as CSV:

```bash
.venv/bin/python -m src.mock.generator --out data/mock
```

[`src/mock/demo_data.py`](src/mock/demo_data.py) writes the same data compactly
for the demo, which runs in the browser without this backend; see the
[frontend README](../webapp/README.md#demo-without-backend).

## Endpoints

| Method | Path | Returns |
|---|---|---|
| GET | `/ping` | health check |
| GET | `/patients` | IDs of all people |
| GET | `/patients/<id>` | months with data for one person |
| GET | `/patternexplorer/<id>` | trains the SOM (`0` = everyone); per cell the statistics of its sequences and where they start |
| POST | `/pixelchart/<id>` | one month as day × time-of-day grid (at day granularity: all weeks), with weather icons; frames the sequences whose start times are posted as `{"starts": ["2024-03-05 08:00:00", ...]}` |
| POST | `/similarpatterns/<id>` | the sequences most similar to the posted `{"patterns": [...]}`, which needs one value for every step of the sequence |

The query parameters are those the frontend sends. The API accepts these
values; the app offers the same, except that it always sends `windowSize=1` and
offers `showTop` from 5 to 20:

| Parameter | Values |
|---|---|
| `attribute` | `heartrate` or `steps` |
| `granularityLevel` | 1 = 1 min, 2 = 15 min, 3 = 1 hour, 4 = 1 day |
| `seqLen` | 2 to 24 time steps |
| `windowSize` | 1 to 10 time steps between the starts of two sequences |
| `norm` | `MinMax` or `Z-Score` |
| `somShape` | 3 to 9 (the map has `somShape` × `somShape` cells) |
| `trainingIter` | 1 to 100, in hundreds of training iterations |
| `month` | a month with data of the person |
| `showTop` | 1 to 100 similar sequences |

Missing or invalid parameters and bodies get the status 400, an unknown person
404 and a wrong HTTP method 405, each with `{"status": "fail", "message": ...}`.

`/similarpatterns` takes an optional `"start": {"patient_id": 1, "time_stamp":
"2024-03-05 08:00:00"}` with the pattern: where the selected sequence starts. It
then comes first in the results, as the input. Each result holds the values of
its own sequence in `sequence`, and those of the whole day (at day granularity:
week) in which it starts in `complete_data`; a sequence can reach into the next
day or week.

Sequences are identified by where they start: the person and the time stamp of
their first value. `/patternexplorer` returns them in `sequence_starts`, per cell
and person as `[first, last]` ranges of time steps counted from `origin`; the
frontend turns a selected cell into the start times it posts to `/pixelchart`.

## Architecture

The backend is organized in four layers. A request for a view passes through
them in this order; the pixel chart needs no analysis and ends after the
preprocessing.

1. **Interface** ([`src/api/`](src/api/)). Each view has its own Flask
   blueprint. The endpoint validates the query parameters and the body
   ([`src/api/utils.py`](src/api/utils.py)) and writes the parameters into the
   default configuration ([`config.json`](config.json)), which is
   loaded anew for every request. An invalid request ends here, with status 400
   or 404.
2. **Data access** ([`src/controller/`](src/controller/)).
   [`datasource.py`](src/controller/datasource.py) reads the tables from the
   synthetic data or from PostgreSQL. The controllers aggregate heart rate by
   its mean and steps by their sum to the requested granularity, with one row
   for every time step; a step without data becomes a gap.
3. **Preprocessing** ([`src/preprocessing/`](src/preprocessing/)). The data of
   every person is cut into sequences of `seqLen` time steps, one starting every
   `windowSize` steps. For the self-organizing map, sequences with gaps are
   dropped and the rest are normalized; for the pixel chart, the values are
   arranged as a grid.
4. **Analysis.** The Pattern Explorer trains a self-organizing map on the
   sequences, assigns every sequence to its closest cell and summarizes each
   cell ([`src/som/`](src/som/)). The similar-pattern search ranks all sequences
   by their Euclidean distance to the selected one
   ([`src/similarity/`](src/similarity/)).

The endpoint returns the result as JSON. The demo in the browser reimplements
layers 2 to 4 in JavaScript; the parity test of the frontend checks that both
implementations give the same answers.

## Tests, lint and format

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/ruff check .
.venv/bin/ruff format --check .
```

The tests run on the synthetic data and need no database.
[`tests/demo_parity.py`](tests/demo_parity.py) is no test itself: it writes the
answers of this backend for the parity test of the demo. Settings for pytest
and ruff are in [`pyproject.toml`](pyproject.toml).

## Dependencies

The direct dependencies are listed in [`requirements.in`](requirements.in).
[`requirements.txt`](requirements.txt) pins them and everything they pull in, so
every installation gets the same versions; regenerate it after changing
`requirements.in` (the command is at the top of the file).
