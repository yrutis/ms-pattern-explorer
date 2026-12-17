# Security Policy

## Project status

This project is released as-is as a research prototype and is **not actively
maintained**. There is:

- no security support,
- no guaranteed response to vulnerability reports, and
- no commitment to provide fixes or coordinated disclosure.

If you intend to run this software, review and harden it yourself and keep the
dependencies up to date. The backend checks the parameters and the body of
every request, but it has no authentication, no limit on the number of
requests, and allows requests from every origin (CORS); do not expose it with
real data. If you find a vulnerability, the most reliable path is to fix
it in your own fork.

## Dependencies

As of December 2026, `npm audit`, `pip-audit` and `trivy` report no known
vulnerabilities in the dependencies of the frontend or the backend. Newer
advisories will appear over time; check the dependencies before you run the app.

## Health data

This software is made for health data. If you use it with real measurements:

- never commit them, nor exports, database dumps, plots or screenshots that show them
- keep them out of this repository's folder, or under `data/`, which is ignored by git
- pass database credentials through `DATABASE_URL`, never in code

This repository contains no data of real people. If you find personal data in
it, please report it privately through GitHub (Security tab,
*Report a vulnerability*) instead of opening a public issue.
