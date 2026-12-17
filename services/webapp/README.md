# Frontend

Vue 3 app with Vuetify 4, Pinia and Plotly, built with Vite. It shows what the
[backend](../backend/README.md) computes: the pixel chart of one person and month,
the Pattern Explorer and the similar patterns.

## Features

- Settings for the data, the time granularity, the sequences and the SOM; they
  apply with _Submit_, and every submit is kept in the history
- Pixel chart of one month per person (or of all weeks at day granularity),
  with the weather of each day
- Pattern Explorer: one small chart per SOM cell, with the part of the day,
  weekday or person of its sequences; clicking a cell frames its sequences in
  the pixel chart, clicking the pixel chart marks the cell of that sequence
- Similar patterns of a sequence chosen in the pixel chart, filterable by
  weekday and part of the day
- Fonts and icons are installed with npm, so the app loads nothing from other
  servers

## Setup

```bash
npm ci
npm run dev
```

Then open http://localhost:8080. The backend must run as well; see the
[README](../../README.md#quick-start).

## Environment

The app expects the backend at `http://127.0.0.1:5001`. To change that, copy
[`.env.example`](.env.example) to `.env.local` and set `VITE_API_URL`.

## Demo without backend

`npm run build:demo` builds an app that needs no backend: Web Workers compute what
the endpoints would answer, from the synthetic data of the backend's generator
([`src/demo/`](src/demo/)). GitHub Pages publishes it
([`pages.yml`](../../.github/workflows/pages.yml)).

```bash
npm run demo:data     # the synthetic data, written by the backend (uses its .venv)
npm run demo          # the demo on http://localhost:8080
npm run build:demo    # writes dist/, for any static web server
```

The demo is a JavaScript version of the backend's computations. A test sends the
same requests to both and compares the answers, down to the statistics of the SOM
when it starts from the backend's weights and order:

```bash
npm run demo:parity   # the backend's answers, written to demo-data/
npm run test:demo
```

The SOM of the demo shuffles the sequences with its own random generator, so its
map can come out mirrored or ordered differently than the backend's; the
procedure is the same.

## Structure

```text
src/
|-- components/
|   |-- ControlPanel.vue     settings, history, and the layout of the views
|   |-- PixelChart.vue       one month (or all weeks) as a heatmap
|   |-- PatternExplorer.vue  the SOM cells
|   `-- SimilarPatterns.vue  the search for similar sequences
|-- demo/                    the demo: data, the backend's computations, Web Workers
|-- request/backend.js       requests to the backend; the demo uses demo/client.js instead
|-- stores/                  Pinia stores for the pixel chart and the similar patterns
|-- api.js                   the request function of the build, and parseField
|-- range.js                 the whole numbers from start to end, like Python's range
`-- sequenceStarts.js        start times of the sequences of a cell
tests/                       tests of the demo: parity with the backend, other cases (node --test)
```

The endpoints it uses are listed in the [backend README](../backend/README.md#endpoints).

## Build, lint and format

```bash
npm run build          # writes dist/
npm run lint           # ESLint
npm run format:check   # Prettier; npm run format rewrites the files
```

Each build also writes `third-party-licenses.txt` to `dist/`: the licenses of
the packages bundled into the app, which minifying removes from the code.
