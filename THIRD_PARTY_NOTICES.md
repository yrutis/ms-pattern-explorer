# Third-Party Notices

MS Pattern Explorer is licensed under the MIT License. It uses third-party
open-source packages, which remain licensed under their own terms.

This file summarizes the license review of December 2026, which covered every
package in `services/backend/requirements.txt` and every runtime package in
`services/webapp/package-lock.json`. It is not a substitute for the license files
of the packages themselves. Re-check the licenses after upgrading dependencies.

## Backend

The runtime packages are distributed under permissive licenses (BSD-3-Clause,
MIT, Apache-2.0, PSF-2.0, and for parts of NumPy 0BSD, Zlib and CC0-1.0), with
two exceptions:

- `psycopg2-binary`: LGPL-3.0-or-later, with an exception for linking with
  OpenSSL. It is only used when `DATA_SOURCE=postgres`. Its wheels bundle
  `libpq` (PostgreSQL License), OpenSSL 3 (Apache-2.0), MIT Kerberos (MIT) and
  OpenLDAP (OpenLDAP Public License); on Linux also Cyrus SASL (BSD-style), PCRE
  (BSD-3-Clause), `libselinux` (public domain), and `keyutils` and `libxcrypt`
  (both LGPL-2.1-or-later).
- The wheels of `numpy` and `scipy` bundle compiled libraries: OpenBLAS
  (BSD-3-Clause) and the GCC runtime libraries `libgfortran` and `libgcc`
  (GPL-3.0-or-later with the GCC Runtime Library Exception 3.1, which allows
  their use with programs under any license) and `libquadmath`
  (LGPL-2.1-or-later). Their notices are in the license files of the installed
  packages.

All of them are installed as separate libraries; none is part of this
repository.

Direct dependencies: `Flask`, `flask-restx`, `flask-cors`, `numpy`, `pandas`,
`scipy`, `MiniSom` (MIT since 2.3.0; earlier versions were CC BY 3.0),
`SQLAlchemy`, `dotmap`, `psycopg2-binary`.

## Frontend

All packages that end up in the built app are distributed under permissive
licenses:

- `vue`, `vuetify`, `pinia` and their runtime dependencies: MIT
- `plotly.js-cartesian-dist-min` (the prebuilt Plotly bundle with the cartesian
  chart types): MIT
- `@mdi/font` (Material Design Icons, including the weather icons): Apache-2.0
- `@fontsource/roboto` (Roboto font): SIL Open Font License 1.1

The build writes the license texts of these packages to
`third-party-licenses.txt` next to the app, as minifying removes them from the
code; the demo links to it.

The build tools (`vite`, `eslint`, `prettier` and their dependencies) are only
used during development and are not part of the built app. Among them, Vite's
CSS minifier `lightningcss` is licensed under MPL-2.0.

## Names and trademarks

The MIT License covers the source code only. It grants no rights to names or
trademarks such as those of the University of Zurich, the Journal of the
American Medical Informatics Association or OpenWeather. The weather conditions
use OpenWeather's icon codes as identifiers only; the icons shown in the app are
Material Design Icons.

The paper cited in the README is published by Oxford University Press under its
own license (CC BY-NC 4.0). None of its text or figures is included here.
