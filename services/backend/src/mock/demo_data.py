"""The synthetic data in a compact file for the demo, which runs in the browser only.

The demo has no backend: it computes the views in the browser, from the same
synthetic data that the backend generates. This module writes that data as one
gzip-compressed file::

    python -m src.mock.demo_data --out ../webapp/demo-data/demo-data.bin.gz

Format, before compression:

- the 4 bytes ``MSPE``, then the length of the header as unsigned 32-bit little-endian integer
- the header, JSON in UTF-8: the first minute, the number of minutes, the people,
  the first hour and number of hours of the weather, and its icon codes
- heart rate, one byte per person and minute, person after person; 255 where the device was not worn
- steps, in the same layout
- weather, one byte per hour: the index of its icon code; 255 where there is none
"""

from __future__ import annotations

import argparse
import gzip
import json
import struct
from pathlib import Path

import numpy as np
import pandas as pd

from src.mock.generator import generate

MAGIC = b"MSPE"
VERSION = 1
MISSING = 255
STAMP = "%Y-%m-%d %H:%M:%S"


def _minute_grid(tables):
    """The first minute and the number of minutes, the same for every person and both measurements."""
    heart_rate = tables["heartrate"]
    people = sorted(int(person) for person in heart_rate["patient_id"].unique())
    first = heart_rate["time_stamp"].min()
    minutes = int((heart_rate["time_stamp"].max() - first) / pd.Timedelta(minutes=1)) + 1
    expected = pd.date_range(first, periods=minutes, freq="min")
    for table in ("heartrate", "steps"):
        for person in people:
            stamps = tables[table].loc[tables[table]["patient_id"] == person, "time_stamp"]
            if not stamps.reset_index(drop=True).equals(pd.Series(expected, name="time_stamp")):
                raise ValueError(f"{table} of person {person} is not one row per minute from {first}")
    return first, minutes, people


def _bytes(values):
    """Whole numbers from 0 to 254 as bytes, MISSING for NaN."""
    present = ~np.isnan(values)
    if np.any((values[present] % 1) != 0) or np.any((values[present] < 0) | (values[present] >= MISSING)):
        raise ValueError("the demo format holds whole numbers from 0 to 254 only")
    return np.where(present, values, MISSING).astype(np.uint8).tobytes()


def encode(tables):
    """The tables of :func:`src.mock.generator.generate` in the demo format, uncompressed."""
    first, minutes, people = _minute_grid(tables)
    weather = tables["weather"].sort_values("time_stamp").reset_index(drop=True)
    icons = sorted(str(icon) for icon in weather["weather_icon"].dropna().unique())
    hours = int((weather["time_stamp"].max() - weather["time_stamp"].min()) / pd.Timedelta(hours=1)) + 1
    hour_of_row = ((weather["time_stamp"] - weather["time_stamp"].min()) / pd.Timedelta(hours=1)).astype(int)
    icon_of_hour = np.full(hours, MISSING, dtype=np.uint8)
    present = weather["weather_icon"].notna().to_numpy()
    icon_of_hour[hour_of_row[present]] = [icons.index(str(icon)) for icon in weather["weather_icon"][present]]

    header = {
        "version": VERSION,
        "start": first.strftime(STAMP),
        "minutes": minutes,
        "people": people,
        "missing": MISSING,
        "weather": {"start": weather["time_stamp"].min().strftime(STAMP), "hours": hours, "icons": icons},
    }
    payload = [
        _bytes(tables[table].sort_values(["patient_id", "time_stamp"])["value"].to_numpy(dtype=float))
        for table in ("heartrate", "steps")
    ]
    head = json.dumps(header, separators=(",", ":")).encode()
    return MAGIC + struct.pack("<I", len(head)) + head + b"".join(payload) + icon_of_hour.tobytes()


def write(path, tables=None):
    """Write the demo file, by default of the standard synthetic data; returns its size in bytes."""
    data = gzip.compress(encode(tables if tables is not None else generate()), compresslevel=9, mtime=0)
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return len(data)


def main():
    """Command line: write the file for the demo to ``--out``."""
    parser = argparse.ArgumentParser(description="Write the synthetic data for the demo in the browser.")
    parser.add_argument("--out", required=True, help="output file, e.g. ../webapp/demo-data/demo-data.bin.gz")
    args = parser.parse_args()
    size = write(args.out)
    print(f"{args.out}: {size / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
