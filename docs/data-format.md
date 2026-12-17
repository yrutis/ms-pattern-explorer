# Data format

The backend reads three tables. With `DATA_SOURCE=mock` (the default) they are
generated in memory; with `DATA_SOURCE=postgres` they are read from the
PostgreSQL database given by `DATABASE_URL`.

## Tables

### `heartrate` and `steps`

One row per person and minute.

| Column | Type | Meaning |
|---|---|---|
| `patient_id` | integer, > 0 | the person; `0` is reserved for "everyone" in the API |
| `time_stamp` | timestamp without time zone | start of the minute |
| `value` | number, may be `NULL` | beats per minute, or steps in that minute; `NULL` where the device was not worn |

The views average heart rate and sum steps when they aggregate to 15 minutes,
1 hour or 1 day. A time step in which every minute is `NULL` stays a gap, for
steps as for heart rate.

### `weather`

One row per hour; the pixel chart uses the value at noon of each day.

| Column | Type | Meaning |
|---|---|---|
| `time_stamp` | timestamp without time zone | start of the hour |
| `temp` | number | temperature in Kelvin; the views do not show it |
| `weather_icon` | text | [OpenWeather icon code](https://openweathermap.org/weather-conditions), e.g. `01d` (clear, day) or `10n` (rain, night); the app shows its own icons for these codes |

## Constraints

- **One calendar year.** The views select data by month only, so all
  measurements have to lie within one calendar year. The backend takes the year
  of the earliest heart rate measurement.
- **Same people in both tables.** The list of people and their months come from
  `heartrate`.
- **A row for every minute.** Where nothing was measured, the row has `NULL`.
  A minute without any row is treated the same way: the views fill it in as a
  gap, so that no sequence joins the values before and after it.

## PostgreSQL

```sql
CREATE TABLE heartrate (patient_id integer NOT NULL, time_stamp timestamp NOT NULL, value double precision);
CREATE TABLE steps     (patient_id integer NOT NULL, time_stamp timestamp NOT NULL, value double precision);
CREATE TABLE weather   (time_stamp timestamp NOT NULL, temp double precision, weather_icon text);

CREATE INDEX ON heartrate (patient_id, time_stamp);
CREATE INDEX ON steps (patient_id, time_stamp);
CREATE INDEX ON weather (time_stamp);
```

To try it with the synthetic data, write it as CSV and load it:

```bash
cd services/backend
export DATABASE_URL=postgresql://user:password@localhost:5432/ms_pattern_explorer
.venv/bin/python -m src.mock.generator --out data/mock
psql "$DATABASE_URL" -c "\copy heartrate FROM 'data/mock/heartrate.csv' CSV HEADER"
psql "$DATABASE_URL" -c "\copy steps FROM 'data/mock/steps.csv' CSV HEADER"
psql "$DATABASE_URL" -c "\copy weather FROM 'data/mock/weather.csv' CSV HEADER"

DATA_SOURCE=postgres .venv/bin/python manage.py run --port 5001
```

`data/` is listed in `.gitignore`: measurements never belong in this repository.
