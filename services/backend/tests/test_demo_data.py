import gzip
import json
import struct

import numpy as np
import pytest

from src.mock.demo_data import MAGIC, MISSING, encode, write
from src.mock.generator import generate


@pytest.fixture(scope="module")
def tables():
    return generate()


def read(raw):
    """Header, minute values per measurement (NaN where missing) and weather icons of an unpacked demo file."""
    assert raw[:4] == MAGIC
    (length,) = struct.unpack("<I", raw[4:8])
    header = json.loads(raw[8 : 8 + length])
    body = np.frombuffer(raw[8 + length :], dtype=np.uint8)
    size = len(header["people"]) * header["minutes"]
    assert len(body) == 2 * size + header["weather"]["hours"]

    def values(part):
        values = part.reshape(len(header["people"]), header["minutes"]).astype(float)
        values[values == MISSING] = np.nan
        return values

    icons = [None if i == MISSING else header["weather"]["icons"][i] for i in body[2 * size :]]
    return header, values(body[:size]), values(body[size : 2 * size]), icons


def test_the_demo_file_holds_the_synthetic_data_exactly(tables, tmp_path):
    path = tmp_path / "demo-data.bin.gz"
    write(path, tables)
    header, heart_rate, steps, icons = read(gzip.decompress(path.read_bytes()))

    assert header["start"] == "2024-03-01 00:00:00" and header["people"] == list(range(1, 9))
    for name, values in (("heartrate", heart_rate), ("steps", steps)):
        expected = tables[name].sort_values(["patient_id", "time_stamp"])["value"].to_numpy()
        np.testing.assert_array_equal(values.ravel(), expected)
    assert icons == tables["weather"].sort_values("time_stamp")["weather_icon"].tolist()


def test_the_demo_file_holds_whole_numbers_only(tables):
    changed = {name: table.copy() for name, table in tables.items()}
    changed["heartrate"].loc[0, "value"] = 72.5
    with pytest.raises(ValueError, match="whole numbers"):
        encode(changed)
