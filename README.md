# University Course Registration System

**Group 04 · Section 2**

**Course** — Software Engineering (CS13477), PSUT

**Instructor** — Dr. Samer El Kababji

## Team members

- Lara Ihssan Toma 20230811
- Leen Munther Hasan 20230333
- Leen Tawfiq Hosary 20230622
- Leen Wael Albitar 20230147

## Project overview

This checkpoint covers demo sign-in and course search. Students sign in with a
fictional account and compare sections by meeting times and seats available.
Registration, the weekly timetable, and dropping sections are later increments.

## Run locally

Use Python 3.11 or later and run these commands from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app src.app run --host 127.0.0.1 --port 8000
```

Open [the demo](http://127.0.0.1:8000), sign in as `leen` with password
`demo-student`, and search for `CS201` or `Data Structures`. Section 01 has
eight seats available and Section 02 is full. The app creates a local SQLite
database at `instance/catalog.sqlite3`.

See the [testing record](docs/testing.md) for the test command and coverage.

## Architecture and diagrams

- [System architecture](docs/architecture.md) — C4 context and container views, plus the main application components.
- [Use case diagram](uml/use_cases.md) — What a student can do in the app.
- [Registration sequence diagram](uml/register_sequence.md) — What happens after a student requests a seat.
- [Course and section data model](uml/data_model.md) — How courses, sections, and meeting times are related.

## Repository structure

- `docs/` contains the [project description](docs/project_description.md), [requirements](docs/requirements.md), [incremental plan](docs/incremental_development_plan.md), architecture, and [traceability](docs/traceability_matrix.md).
- `src/` contains the Flask prototype and `tests/` contains automated tests.
- `uml/` contains the editable project diagrams.

## Incremental development

- [v0.1.0-design](https://github.com/laraihsan192/group04-course-registration/tree/v0.1.0-design) — Reviewed design for demo sign-in and course search.
- `v0.1.0` — Working checkpoint of demo sign-in and course search.

## Contributions

Lara Ihssan Toma, Leen Munther Hasan, Leen Tawfiq Hosary, and Leen Wael Albitar shared responsibility for the project scope, requirements, incremental plan, architecture, and diagrams. We also reviewed the design documents and
prepared the first design checkpoint as a group. Team members used the
GitHub accounts below to record commits for the shared work.

| GitHub account | Commits on `main` before this update |
| --- | ---: |
| `laraihsan192` | 6 |
| `leenhasannn` | 5 |
| `leenhus` | 4 |
| `leennbitar` | 3 |

The counts exclude merge commits.
