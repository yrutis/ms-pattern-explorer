import pandas as pd
import pytest

from src.part_of_day import PARTS_OF_DAY, part_of_day, part_of_day_shares


@pytest.mark.parametrize(
    "time, expected",
    [
        ("02:59", "night"),
        ("03:00", "morning"),
        ("08:59", "morning"),
        ("09:00", "afternoon"),
        ("14:59", "afternoon"),
        ("15:00", "evening"),  # 15:00 to 15:29 used to fall through to "night"
        ("15:15", "evening"),
        ("20:59", "evening"),
        ("21:00", "night"),
        ("23:59", "night"),
    ],
)
def test_every_minute_has_exactly_one_part_of_day(time, expected):
    assert part_of_day([f"2024-03-04 {time}"])[0] == expected


def test_shares_cover_all_parts_and_add_up_to_one():
    stamps = pd.date_range("2024-03-04", periods=24 * 60, freq="min")
    shares = part_of_day_shares(stamps)
    assert list(shares) == list(PARTS_OF_DAY)
    assert shares == {"morning": 0.25, "afternoon": 0.25, "evening": 0.25, "night": 0.25}
