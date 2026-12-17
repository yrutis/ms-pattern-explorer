"""Synthetic heart rate, step and weather data for demos and tests.

The data imitates the minute-level output of a consumer fitness wearable for a
handful of fictional people, plus hourly weather. Nothing in it is derived from
real measurements: every parameter below is a plausible textbook value chosen by
hand, and the same seed always produces exactly the same data.

What the data contains, so that the views have something to find:

- a sleep/wake rhythm that shifts by about an hour on weekends
- short walks during the day, commutes on workdays, longer walks on weekends
- workouts on some days: runs (many steps, high heart rate) and rides
  (few steps, high heart rate)
- fewer walks on rainy days
- gaps: the device is taken off for charging every evening, and a few whole
  days are missing

Use as a library::

    from src.mock.generator import generate
    tables = generate()  # {"heartrate": DataFrame, "steps": DataFrame, "weather": DataFrame}

Use from the command line, for example to load the tables into Postgres::

    python -m src.mock.generator --out data/mock
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.signal import lfilter

DEFAULT_SEED = 7
DEFAULT_PERSONS = 8
DEFAULT_START = "2024-03-01"
DEFAULT_DAYS = 92  # 1 March to 31 May

MINUTES_PER_DAY = 24 * 60

# Weather states as OpenWeather icon codes, without the day/night suffix.
WEATHER_STATES = ["01", "02", "03", "04", "10", "09"]
RAINY_STATES = {"09", "10", "13"}


@dataclass(frozen=True)
class Person:
    """Habits of one fictional person, from which the generator simulates every minute."""

    patient_id: int
    resting_hr: float  # beats per minute, awake and at rest
    wake_minute: float  # usual wake-up time on workdays, minutes after midnight
    sleep_hours: float
    walks_per_day: float  # expected short walks per day, commutes not included
    workouts_per_week: float
    workout_minute: float  # usual start of a workout, minutes after midnight
    runs_share: float  # share of workouts that are runs; the rest are rides
    commutes: bool  # walks to and from work on Monday to Friday
    hike_probability: float  # chance of a long walk on a dry weekend day
    charge_minute: int  # when the device is taken off for charging
    charge_minutes: int
    missing_days: frozenset


# Daily routines of the fictional people. Each person gets one of these,
# varied a little by the random generator, so that the people differ in ways
# the views can show.
#   resting heart rate, wake-up hour, hours of sleep, walks per day,
#   workouts per week, workout hour, share of runs, commutes, weekend hikes
ROUTINES = [
    (66, 6.5, 7.5, 2.5, 0.5, 18.5, 0.5, True, 0.3),  # commuter, little sport
    (60, 7.75, 7.5, 2.0, 3.5, 18.5, 1.0, True, 0.3),  # evening runner
    (68, 6.75, 7.5, 5.5, 0.0, 0.0, 0.0, False, 0.5),  # many walks, e.g. with a dog
    (72, 9.5, 7.5, 2.0, 1.0, 20.5, 0.5, False, 0.2),  # night owl
    (78, 7.25, 8.5, 1.5, 0.0, 0.0, 0.0, False, 0.1),  # hardly active
    (56, 5.75, 7.0, 2.5, 4.0, 6.25, 1.0, True, 0.4),  # morning runner
    (62, 7.0, 7.5, 2.0, 3.0, 18.0, 0.1, True, 0.3),  # cyclist
    (70, 7.0, 8.0, 2.5, 1.0, 9.0, 0.5, True, 0.9),  # weekend hiker
]


def _make_people(rng: np.random.Generator, n: int, days: int) -> list[Person]:
    """``n`` fictional people: the routines of ``ROUTINES`` in turn, each varied at random."""
    people = []
    for patient_id in range(1, n + 1):
        (resting_hr, wake_hour, sleep_hours, walks, workouts, workout_hour, runs_share, commutes, hikes) = ROUTINES[
            (patient_id - 1) % len(ROUTINES)
        ]
        people.append(
            Person(
                patient_id=patient_id,
                resting_hr=resting_hr + rng.normal(0, 2),
                wake_minute=wake_hour * 60 + rng.normal(0, 10),
                sleep_hours=sleep_hours + rng.normal(0, 0.2),
                walks_per_day=walks * rng.uniform(0.85, 1.15),
                workouts_per_week=workouts,
                workout_minute=workout_hour * 60 + rng.normal(0, 15),
                runs_share=runs_share,
                commutes=commutes,
                hike_probability=hikes,
                charge_minute=int(rng.integers(18 * 60, 22 * 60)),
                charge_minutes=int(rng.integers(30, 90)),
                missing_days=frozenset(rng.choice(days, size=int(rng.integers(0, 4)), replace=False).tolist()),
            )
        )
    return people


def _make_weather(rng: np.random.Generator, start: pd.Timestamp, days: int):
    """Hourly weather and one rainy/dry flag per day."""
    day_of_year = (start + pd.to_timedelta(np.arange(days), unit="D")).day_of_year.to_numpy()
    seasonal = 10 - 10 * np.cos(2 * np.pi * (day_of_year - 20) / 365)

    anomaly = np.zeros(days)
    for d in range(1, days):
        anomaly[d] = 0.7 * anomaly[d - 1] + rng.normal(0, 1.8)
    daily_mean = seasonal + anomaly

    states = []
    state = "02"
    for d in range(days):
        if rng.random() > 0.6:  # the weather changes on about 40 % of days
            state = str(rng.choice(WEATHER_STATES, p=[0.22, 0.2, 0.16, 0.16, 0.16, 0.1]))
        if state in RAINY_STATES and daily_mean[d] < 2:
            state = "13"  # snow
        states.append(state)

    hours = np.arange(days * 24)
    hour_of_day = hours % 24
    temp_c = np.repeat(daily_mean, 24) + 4 * np.sin(2 * np.pi * (hour_of_day - 9) / 24)
    temp_c += rng.normal(0, 0.5, size=hours.size)
    suffix = np.where((hour_of_day >= 6) & (hour_of_day < 20), "d", "n")
    icons = np.char.add(np.repeat(np.array(states), 24), suffix)

    weather = pd.DataFrame(
        {
            "time_stamp": start + pd.to_timedelta(hours, unit="h"),
            "temp": np.round(temp_c + 273.15, 2),  # Kelvin, as OpenWeather reports it
            "weather_icon": icons,
        }
    )
    rainy = np.array([s in RAINY_STATES for s in states])
    return weather, rainy


def _add_bout(steps, intensity, begin, length, cadence, effort, rng):
    """Write one bout of activity into the minute arrays."""
    begin = int(max(begin, 0))
    end = int(min(begin + max(int(length), 1), steps.size))
    if end <= begin:
        return
    n = end - begin
    steps[begin:end] = np.maximum(cadence + rng.normal(0, 4, size=n), 0)
    intensity[begin:end] = np.maximum(intensity[begin:end], effort)


def _simulate_person(person: Person, rng, start: pd.Timestamp, days: int, rainy: np.ndarray):
    """Heart rate and steps of one person for every minute; NaN while the device is not worn."""
    total = days * MINUTES_PER_DAY
    asleep = np.zeros(total, dtype=bool)
    steps = np.zeros(total)
    intensity = np.zeros(total)  # extra heart rate above rest, before smoothing
    weekdays = (start + pd.to_timedelta(np.arange(days), unit="D")).day_of_week.to_numpy()

    previous_bed = 0
    for d in range(days):
        weekend = weekdays[d] >= 5
        day0 = d * MINUTES_PER_DAY
        wake = day0 + person.wake_minute + (75 if weekend else 0) + rng.normal(0, 25)
        awake_hours = 24 - person.sleep_hours + rng.normal(0, 0.5)
        bed = wake + awake_hours * 60
        asleep[int(previous_bed) : int(wake)] = True
        previous_bed = bed

        awake_from, awake_to = int(wake), int(min(bed, total))

        # Moving around at home or at work: a few steps in some of the minutes.
        span = max(awake_to - awake_from, 0)
        pottering = rng.random(span) < 0.15
        steps[awake_from:awake_to] = np.where(pottering, rng.integers(1, 16, size=span), 0)

        walk_factor = (0.7 if rainy[d] else 1.0) * (1.2 if weekend else 1.0)
        for _ in range(rng.poisson(person.walks_per_day * walk_factor)):
            begin = rng.uniform(awake_from, max(awake_to - 20, awake_from + 1))
            cadence = rng.uniform(85, 115)
            _add_bout(steps, intensity, begin, rng.gamma(2, 4) + 3, cadence, 0.22 * cadence, rng)

        if person.commutes and not weekend:
            for at, length in ((wake - day0 + 50, 12), (12.25 * 60, 8), (17.5 * 60, 12)):
                cadence = rng.uniform(95, 115)
                _add_bout(
                    steps,
                    intensity,
                    day0 + at + rng.normal(0, 12),
                    length + rng.normal(0, 3),
                    cadence,
                    0.22 * cadence,
                    rng,
                )

        if weekend and not rainy[d] and rng.random() < person.hike_probability:
            cadence = rng.uniform(90, 105)
            _add_bout(
                steps, intensity, day0 + rng.uniform(10, 14) * 60, rng.uniform(60, 150), cadence, 0.25 * cadence, rng
            )

        if rng.random() < person.workouts_per_week / 7:
            begin = day0 + person.workout_minute + rng.normal(0, 30)
            length = rng.uniform(30, 60)
            if rng.random() < person.runs_share:
                cadence = rng.uniform(150, 170)
                _add_bout(steps, intensity, begin, length, cadence, 0.45 * cadence, rng)
            else:  # a ride: hardly any steps, but a high heart rate
                _add_bout(steps, intensity, begin, length, rng.uniform(0, 8), rng.uniform(50, 70), rng)
    asleep[int(previous_bed) :] = True

    # Heart rate: rest level, lower in sleep, a small daily rhythm, plus the
    # effort of each bout. A first-order filter makes it rise and recover over
    # a few minutes instead of jumping.
    minute_of_day = np.arange(total) % MINUTES_PER_DAY
    daily_drift = np.repeat(rng.normal(0, 1.5, size=days), MINUTES_PER_DAY)
    rhythm = 3 * np.sin(2 * np.pi * (minute_of_day - 9 * 60) / MINUTES_PER_DAY)
    target = person.resting_hr + daily_drift + rhythm + np.where(asleep, -9, 6) + intensity
    alpha = 0.15
    heart_rate = lfilter([alpha], [1, alpha - 1], target, zi=[target[0] * (1 - alpha)])[0]
    heart_rate = np.clip(np.round(heart_rate + rng.normal(0, 2, size=total)), 40, 200)

    steps = np.round(np.where(asleep, 0, steps))

    # Gaps: charging every evening and a few days without the device.
    worn = np.ones(total, dtype=bool)
    for d in range(days):
        if d in person.missing_days:
            worn[d * MINUTES_PER_DAY : (d + 1) * MINUTES_PER_DAY] = False
        else:
            begin = d * MINUTES_PER_DAY + person.charge_minute + int(rng.integers(-20, 20))
            worn[begin : begin + person.charge_minutes] = False
    heart_rate = np.where(worn, heart_rate, np.nan)
    steps = np.where(worn, steps, np.nan)

    time_stamp = start + pd.to_timedelta(np.arange(total), unit="min")
    ids = np.full(total, person.patient_id)
    return (
        pd.DataFrame({"patient_id": ids, "time_stamp": time_stamp, "value": heart_rate}),
        pd.DataFrame({"patient_id": ids, "time_stamp": time_stamp, "value": steps}),
    )


def generate(
    seed: int = DEFAULT_SEED, persons: int = DEFAULT_PERSONS, start: str = DEFAULT_START, days: int = DEFAULT_DAYS
) -> dict:
    """Create the three tables the backend reads.

    Returns a dict with the DataFrames ``heartrate`` and ``steps`` (columns
    ``patient_id``, ``time_stamp``, ``value``; one row per person and minute,
    ``NaN`` where the device was not worn) and ``weather`` (columns
    ``time_stamp``, ``temp`` in Kelvin, ``weather_icon``; one row per hour).
    All data lies within one calendar year, as the views expect.
    """
    start_ts = pd.Timestamp(start)
    if (start_ts + pd.Timedelta(days=days - 1)).year != start_ts.year:
        raise ValueError("the mock period must lie within one calendar year")

    rng = np.random.default_rng(seed)
    weather, rainy = _make_weather(rng, start_ts, days)
    heart_rates, step_counts = [], []
    for person in _make_people(rng, persons, days):
        heart_rate, steps = _simulate_person(person, rng, start_ts, days, rainy)
        heart_rates.append(heart_rate)
        step_counts.append(steps)

    return {
        "heartrate": pd.concat(heart_rates, ignore_index=True),
        "steps": pd.concat(step_counts, ignore_index=True),
        "weather": weather,
    }


def main():
    """Command line: write the three tables as CSV files to ``--out``."""
    parser = argparse.ArgumentParser(description="Write synthetic heartrate, steps and weather tables as CSV.")
    parser.add_argument("--out", default="data/mock", help="output folder (default: data/mock)")
    parser.add_argument("--seed", type=int, default=DEFAULT_SEED)
    parser.add_argument("--persons", type=int, default=DEFAULT_PERSONS)
    parser.add_argument("--start", default=DEFAULT_START, help="first day, YYYY-MM-DD")
    parser.add_argument("--days", type=int, default=DEFAULT_DAYS)
    args = parser.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    for name, table in generate(args.seed, args.persons, args.start, args.days).items():
        path = out / f"{name}.csv"
        table.to_csv(path, index=False)
        print(f"{path}: {len(table)} rows")


if __name__ == "__main__":
    main()
