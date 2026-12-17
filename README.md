# MS Pattern Explorer

[![CI](https://github.com/yrutis/ms-pattern-explorer/actions/workflows/ci.yml/badge.svg)](https://github.com/yrutis/ms-pattern-explorer/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
![Python 3.12](https://img.shields.io/badge/Python-3.12-blue)
![Flask 3](https://img.shields.io/badge/Flask-3-000000)
![Vue 3](https://img.shields.io/badge/Vue-3-42b883)
![Vite 8](https://img.shields.io/badge/Vite-8-646cff)

> [!IMPORTANT]
> **Released as-is.** This is the research prototype of a Master's thesis at the
> University of Zurich, published for transparency and reuse. It is not actively
> maintained, and there is no support. Feel free to fork and adapt it under the
> [MIT License](LICENSE).

MS Pattern Explorer is a visual analytics tool for minute-level data of fitness
wearables: heart rate and step counts. It cuts the data into short sequences,
groups similar sequences with a self-organizing map (SOM), searches for
sequences similar to a chosen one, and shows in what context the patterns occur:
time of day, weekday, person and the weather of the day.

![The app with synthetic data: on the left the settings, in the middle one month of one person as a pixel chart, on the right the Pattern Explorer with one selected cell, whose sequences are framed in the pixel chart](docs/images/overview.png)

*Screenshot with synthetic data. The selected cell (bottom left) holds
sequences in which the heart rate rises after the night; the pixel chart frames
where they occur.*

## Demo

**[Try the demo](https://yrutis.github.io/ms-pattern-explorer/)**, the whole app on the synthetic data,
without installing anything. It has no backend: the browser computes everything
the backend computes, in Web Workers, with a JavaScript version of the backend's
code. A test checks that both give the same answers. Only the map of the Pattern
Explorer differs: the demo shuffles the sequences for training with another
random generator, so its map can be mirrored and group the sequences somewhat
differently.

## Background

Fitness wearables record heart rate and steps every minute, for months. In
research on chronic diseases such as multiple sclerosis (MS), such data can show
how daily activity and its rhythm differ between people and change over time.
Daily averages hide most of this, and the raw minutes are too many to read.
MS Pattern Explorer finds recurring short patterns and puts them back into time
and context: which patterns occur, when, for whom, and in what weather.

Yves Rutishauser developed MS Pattern Explorer in his Master's thesis
*Interactive Visual Exploration of Temporal Activity Patterns: A Design Study
Approach for Multiple Sclerosis Patient Data* (2022), supervised by Prof. Dr.
Jürgen Bernard in the Interactive Visual Data Analysis Group of the Department of
Informatics, University of Zurich. The thesis was nominated for the
[SDG Impact Award 2023](https://www.oec.uzh.ch/en/faculty/responsibility/impact-and-engagement-awards/impact-and-engagement-awards-2023.html)
of the Faculty of Business, Economics and Informatics for its contribution to
UN Sustainable Development Goal 3, Good Health and Well-being. It is not part of
this repository, but it led to the following paper, which describes the tool and
its evaluation with clinicians, data scientists and non-experts:

> Gabriela Morgenshtern, Yves Rutishauser, Christina Haag, Viktor von Wyl, Jürgen Bernard.
> **MS Pattern Explorer: interactive visual exploration of temporal activity patterns for multiple sclerosis.**
> *Journal of the American Medical Informatics Association* 31(11), 2496–2506, 2024.
> [doi:10.1093/jamia/ocae230](https://doi.org/10.1093/jamia/ocae230)

## People

- **Yves Rutishauser** designed and developed MS Pattern Explorer in his Master's thesis.
- **Jürgen Bernard** supervised the thesis.
- **Gabriela Morgenshtern** led the write-up of the paper.
- **Christina Haag** and **Viktor von Wyl** contributed their expertise in the
  health domain.

The project brought together digital health research, data science and
human-centered artificial intelligence, in a collaboration of the Interactive
Visual Data Analysis Group and the Digital Society Initiative of the University
of Zurich.

## No real data

This repository contains code only, and no measurements of real people.

By default the backend runs on **synthetic data** for eight fictional people over
three months, created in memory by
[`services/backend/src/mock/generator.py`](services/backend/src/mock/generator.py).
Each person follows a different daily routine (commuter, evening runner, night owl,
cyclist and others), with weekends, rainy days, workouts and gaps where the device
was not worn. The parameters are textbook values chosen by hand; nothing is
derived from real measurements. All screenshots show this synthetic data.

## Intended use

MS Pattern Explorer is a research prototype for exploring data visually. It is
**not a medical device**: it does not diagnose, monitor or treat any disease,
and its views are no basis for medical decisions. A pattern it shows can come
from the device, from gaps in the data or from the chosen settings (time
granularity, sequence length, normalization), not only from behavior or health.
Check every finding against the data and with qualified experts.

## Views

- **Overview (pixel chart):** one month of one person, one row per day and one
  column per hour (or per 15 minutes, per minute), with the weather of each day.
- **Pattern Explorer:** every sequence of the chosen length, grouped by a SOM.
  Each cell shows the mean, the middle half and the range of its sequences, and
  when they occur. Clicking a cell frames its sequences in the overview. The
  (i) button in the app explains a cell.
- **Similar patterns:** the sequences closest to a chosen one (Euclidean
  distance), for one person or for everyone.
- **History:** earlier configurations, to go back to them.

The settings apply with *Submit*; choosing another person or month changes the
overview at once. Clicking a cell of the overview marks the cell of the Pattern
Explorer that holds the sequence starting there.

With the synthetic data, one person at hourly granularity takes well under a
second. The largest setting, everyone at 1-minute granularity with sequences of
24 minutes on a 9 × 9 map (almost a million sequences), takes about 5 seconds.

## Quick start

Backend (Python 3.12):

```bash
cd services/backend
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python manage.py run --port 5001
```

Frontend (Node.js 20.19, 22.13, or 24 and later):

```bash
cd services/webapp
npm ci
npm run dev
```

Then open http://localhost:8080. The commands are for macOS and Linux; the app is
made for desktop screens.

## Using your own data

Set `DATA_SOURCE=postgres` and `DATABASE_URL` to read the tables `heartrate`,
`steps` and `weather` from PostgreSQL instead. The columns, and how to load the
synthetic data into a database, are in [docs/data-format.md](docs/data-format.md).

## Project structure

```text
.
|-- services/backend/   Flask API: aggregation, sequences, SOM, similar-pattern search
|   |-- src/mock/       generator of the synthetic data
|   `-- tests/          pytest suite, runs on the synthetic data
|-- services/webapp/    Vue 3 frontend with Vuetify and Pinia, charts with Plotly, built with Vite
|   `-- src/demo/       the demo: the backend's computations in JavaScript, in Web Workers
`-- docs/               data format, images and the script that takes the screenshots
```

## Development

Backend: tests, lint, format.

```bash
cd services/backend
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m pytest
.venv/bin/ruff check . && .venv/bin/ruff format --check .
```

Frontend: lint, format, build.

```bash
cd services/webapp
npm run lint && npm run format:check && npm run build
```

The same checks run on GitHub Actions for pushes to `main` and for pull
requests, together with a secret scan and the parity test of the demo
([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).
[`pages.yml`](.github/workflows/pages.yml) publishes the demo on GitHub Pages; how
to build and test it is in the [frontend README](services/webapp/README.md#demo-without-backend).

Python dependencies: the direct ones are listed in
[`requirements.in`](services/backend/requirements.in); `requirements.txt` pins
them and everything they pull in. After changing `requirements.in`, regenerate
it as described at the top of `requirements.txt`.

The screenshots in this README and in the help dialog of the app are taken by
[`docs/scripts/screenshots.py`](docs/scripts/screenshots.py) from the running app.

## Citation

If you use this software, please cite the paper above. GitHub shows the citation
under *Cite this repository*, from [CITATION.cff](CITATION.cff).

```bibtex
@article{morgenshtern2024mspatternexplorer,
  author  = {Morgenshtern, Gabriela and Rutishauser, Yves and Haag, Christina and von Wyl, Viktor and Bernard, J{\"u}rgen},
  title   = {{MS Pattern Explorer}: interactive visual exploration of temporal activity patterns for multiple sclerosis},
  journal = {Journal of the American Medical Informatics Association},
  volume  = {31},
  number  = {11},
  pages   = {2496--2506},
  year    = {2024},
  doi     = {10.1093/jamia/ocae230}
}
```

## Maintenance and contributions

This project is published as-is and is **not actively maintained**. Issues and
pull requests are generally not monitored, triaged or merged. You are welcome to
fork the repository and adapt it under the [MIT License](LICENSE).

## Security

This prototype comes without security support. Review and harden it before you
run it anywhere public. See [SECURITY.md](SECURITY.md).

## License

The source code is licensed under the [MIT License](LICENSE).

Third-party packages keep their own licenses; see
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The paper is published by
Oxford University Press under its own license and is not part of this repository.
