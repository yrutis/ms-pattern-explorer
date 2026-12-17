"""Answers of the backend for the parity test of the demo, which computes the same in the browser.

Writes, for a set of requests, what the backend answers, as JSON files for
services/webapp/tests/demo-parity.test.js. For the Pattern Explorer it also
writes the shuffled order of the sequences and the initial weights of the SOM:
the demo shuffles with another random generator, so the test gives it these to
check that training and statistics come out the same::

    python -m tests.demo_parity --out ../webapp/demo-data/parity
"""

import argparse
import json
import os
from pathlib import Path

import numpy as np

os.environ.setdefault("DATA_SOURCE", "mock")

from src import create_app  # noqa: E402
from src.api.utils import parse_som_args  # noqa: E402
from src.preprocessing.som_preprocessor import SOMPreprocessor  # noqa: E402
from src.som.training import SHUFFLE_SEED, TrainSom  # noqa: E402
from src.som.utils import load_config  # noqa: E402

BASE = dict(windowSize=1, norm="MinMax")

PIXEL_CHARTS = [
    (
        1,
        dict(attribute="heartrate", granularityLevel=3, seqLen=6, month=3),
        ["2024-03-05 08:00:00", "2024-03-31 22:00:00"],
    ),
    (2, dict(attribute="steps", granularityLevel=1, seqLen=6, month=4), None),
    (1, dict(attribute="steps", granularityLevel=3, seqLen=6, month=3), None),  # with a day without the device
    (8, dict(attribute="heartrate", granularityLevel=2, seqLen=6, month=5), ["2024-05-17 23:45:00"]),
    (3, dict(attribute="steps", granularityLevel=4, seqLen=3, month=3), ["2024-03-01 00:00:00", "2024-05-31 00:00:00"]),
    (5, dict(attribute="heartrate", granularityLevel=4, seqLen=3, month=3), None),
]

SIMILAR_PATTERNS = [
    (1, dict(attribute="heartrate", granularityLevel=3, seqLen=6, showTop=10), [70, 72, 80, 95, 90, 75]),
    (0, dict(attribute="steps", granularityLevel=2, seqLen=4, showTop=20), [0, 400, 900, 150]),
    (2, dict(attribute="heartrate", granularityLevel=1, seqLen=12, showTop=5), [60 + k for k in range(12)]),
    (0, dict(attribute="steps", granularityLevel=4, seqLen=3, showTop=10), [8000, 12000, 6000]),
    (1, dict(attribute="heartrate", granularityLevel=3, seqLen=6, showTop=10), ["null"] * 6),
    (0, dict(attribute="heartrate", granularityLevel=3, seqLen=6, windowSize=3, showTop=10), [70, 72, 80, 95, 90, 75]),
]

# the selected sequence comes first, also when others are just as close or closer
SIMILAR_PATTERNS_FROM = [
    (1, dict(attribute="steps", granularityLevel=2, seqLen=6, showTop=10), [0] * 6, "2024-03-20 00:00:00"),
    (
        0,
        dict(attribute="heartrate", granularityLevel=3, seqLen=6, showTop=10),
        [70, 72, 80, 95, 90, 75],
        "2024-03-05 08:00:00",
    ),
    # sequences that reach into the next day or week
    (
        1,
        dict(attribute="heartrate", granularityLevel=3, seqLen=6, showTop=5),
        [60, 58, 57, 57, 58, 60],
        "2024-03-05 22:00:00",
    ),
    (1, dict(attribute="steps", granularityLevel=4, seqLen=3, showTop=5), [8000, 9000, 7000], "2024-03-10 00:00:00"),
]

# checked like the backend: 400, 404 or 405
EXPLORER = dict(attribute="steps", granularityLevel=3, seqLen=6, somShape=4, trainingIter=5)
CHART = dict(attribute="steps", granularityLevel=3, seqLen=6, month=3)
SEARCH = dict(attribute="steps", granularityLevel=3, seqLen=6, showTop=5)
INVALID = [
    ("GET", "/patternexplorer/1", dict(EXPLORER, seqLen=0), None),
    ("GET", "/patternexplorer/1", dict(EXPLORER, trainingIter="1e1"), None),
    ("GET", "/patternexplorer/99", EXPLORER, None),
    ("POST", "/patternexplorer/1", EXPLORER, {}),
    ("GET", "/patients/0", {}, None),
    ("POST", "/pixelchart/1", dict(CHART, month=7), {}),
    ("POST", "/pixelchart/0", CHART, {}),
    ("POST", "/pixelchart/1", CHART, [1, 2]),
    ("POST", "/pixelchart/1", CHART, {"starts": 5}),
    ("POST", "/similarpatterns/1", SEARCH, "text"),
]

PATTERN_EXPLORERS = [
    (1, dict(attribute="heartrate", granularityLevel=3, seqLen=6, norm="MinMax", somShape=7, trainingIter=50)),
    (0, dict(attribute="steps", granularityLevel=2, seqLen=8, norm="Z-Score", somShape=5, trainingIter=20)),
    (0, dict(attribute="heartrate", granularityLevel=4, seqLen=3, norm="MinMax", somShape=4, trainingIter=10)),
    (
        0,
        dict(attribute="steps", granularityLevel=3, seqLen=6, windowSize=4, norm="MinMax", somShape=4, trainingIter=10),
    ),
    (3, dict(attribute="heartrate", granularityLevel=1, seqLen=24, norm="MinMax", somShape=9, trainingIter=100)),
]


def som_start(patient_id, query):
    """The order and initial weights with which the backend trains the SOM for this request."""
    config = parse_som_args(load_config(), dict(BASE, **query), patient_id)
    preprocessor = SOMPreprocessor(config)
    preprocessor.run_preprocessing()
    # the order in which TrainSom shuffles the sequences
    order = np.random.RandomState(SHUFFLE_SEED).permutation(len(preprocessor.X_normalized))
    trainer = TrainSom(config=config, data=preprocessor.X_normalized, model="som")
    trainer.som.pca_weights_init(preprocessor.X_normalized[order])
    return {"order": order.tolist(), "weights": trainer.som.get_weights().ravel().tolist()}


def main():
    parser = argparse.ArgumentParser(description="Write the backend's answers for the parity test of the demo.")
    parser.add_argument("--out", required=True)
    out = Path(parser.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    client = create_app().test_client()
    cases = []

    def answer(name, method, path, query=None, body=None, start=None):
        response = client.open(path, method=method, query_string=query, json=body)
        case = {"name": name, "method": method, "path": path, "query": query or {}, "body": body}
        case.update(status=response.status_code, answer=response.get_json())
        if start is not None:
            case["start"] = start
        (out / f"{len(cases):02d}.json").write_text(json.dumps(case))
        cases.append(f"{len(cases):02d}.json")
        print(f"{name}: {response.status_code}")

    answer("patients", "GET", "/patients")
    answer("months of person 1", "GET", "/patients/1")
    answer("months of an unknown person", "GET", "/patients/99")
    for person, query, starts in PIXEL_CHARTS:
        name = f"pixel chart {person} {query}"
        answer(name, "POST", f"/pixelchart/{person}", dict(BASE, **query), {"starts": starts})
    for person, query, pattern in SIMILAR_PATTERNS:
        name = f"similar patterns {person} {query}"
        answer(name, "POST", f"/similarpatterns/{person}", dict(BASE, **query), {"patterns": pattern})
    for person, query, pattern, start in SIMILAR_PATTERNS_FROM:
        body = {"patterns": pattern, "start": {"patient_id": 1, "time_stamp": start}}
        answer(
            f"similar patterns {person} from {start}", "POST", f"/similarpatterns/{person}", dict(BASE, **query), body
        )
    for method, path, query, body in INVALID:
        answer(f"invalid: {method} {path} {query} {body}", method, path, dict(BASE, **query), body)
    for person, query in PATTERN_EXPLORERS:
        query = dict(BASE, **query)
        start = som_start(person, query)
        answer(f"pattern explorer {person} {query}", "GET", f"/patternexplorer/{person}", query, start=start)

    (out / "cases.json").write_text(json.dumps(cases))


if __name__ == "__main__":
    main()
