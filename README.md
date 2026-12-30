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

Students can sign in, search the course catalog, compare sections, register,
view their weekly timetable, and drop sections. Registration checks prerequisites,
seat availability, and timetable conflicts. The demo uses fictional records and
separate registration and drop periods.

## Run locally

Use Python 3.11 or later. Run these commands from the repository root.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m flask --app src.app run --host 127.0.0.1 --port 8000
```

Open [the demo](http://127.0.0.1:8000). On Windows PowerShell, activate the
environment with `.venv\Scripts\Activate.ps1`.

| Demo username | Password | Example |
| --- | --- | --- |
| `leen` | `demo-student` | Eligible for CS201 and AI301 |
| `S1002` | `demo123` | Eligible for CS201 and the last seat in STAT201 |
| `S1003` | `demo123` | Missing the CS201 prerequisite |

After sign-in, your timetable opens first. Choose **Find a course** or **Catalog**
to search for CS201 by code or “Data Structures” by title. Section 01 has
available seats and Section 02 is full. The `leen` demo student already passed
CS201 and can choose **Repeat course**. While enrolled in Section 01, select
Section 03 and choose **Switch sections** to replace Section 01.
After enrolling in CS201 Section 01, AI301 Section 01 is rejected for overlap
and CS220 Section 01 is accepted because it starts exactly when CS201 ends.
To try a switch without a retake, register for CS220 Section 01 first. The
catalog labels it **Enrolled** and offers **Switch section** for Section 02.
Open **My timetable** to see the enrolled meetings. Dropping a section there
removes its meetings and frees a seat in the catalog. Wide screens show a weekly grid above the list of sections.

For a full section, choose **Notify me** to add a seat alert. When a drop or
section switch frees a seat, the alert appears under **Seat alerts** on
**My timetable**. Use **Check current availability** to return to the catalog.
Students can cancel a pending alert or dismiss one they have read. Alerts
appear in the app and seats remain available to any eligible student who
registers first.

To demo the alert, register for the only seat in STAT201 as `leen`. In a
separate browser session, sign in as `S1002` and choose **Notify me** for
STAT201. Drop the section as `leen`, then reload the timetable for `S1002`.

The default demo database is `instance/catalog.sqlite3`. Set `COURSE_DB`
to a new file path for a clean demo. Set `COURSE_REGISTRATION_OPEN=0` or
`COURSE_DROP_OPEN=0` before starting Flask to close either period. Both periods
default to open. The sample accounts use local demo authentication.

## Testing and evaluation

Direct a coding agent to review the feature branch against its PR base, run the
full test suite, and report which requirements the tests cover. Ask it to identify
failures and missing coverage by file and test name. Use a disposable database
for any browser checks.

```sh
python -m unittest discover -s tests -v
```

A teammate verifies the report against the requirements and traceability matrix,
then checks the main flows in Safari before merging. Record the tested commit,
results, and any unverified checks in [the testing record](docs/testing.md).

## Architecture and diagrams

- [System architecture](docs/architecture.md) — C4 context, container and
  component views, with editable sources and rendered diagrams.
- [Use case diagram and descriptions](uml/use_cases.md) — Student goals and
  required registration checks.
- [Registration sequence](uml/register_sequence.md) and [activity](uml/rendered/registration_activity.svg) — Transaction flow and rejection paths.
- [Domain and data models](uml/data_model.md) — Domain relationships and SQLite tables.
- [Traceability](docs/traceability_matrix.md) — Requirements, use cases, implementation and tests.

## Repository structure

- `src/` contains the Flask application, SQLite access, enrollment rules, and templates.
- `data/` contains the fictional catalog seed.
- `docs/` contains the project description, requirements, design and test evidence.
- `uml/` contains editable PlantUML diagrams and SVG renders.
- `tests/` contains automated form and database integration tests.
- `prompts/` contains implementation task briefs.

## Incremental development

- [Final release v1.0.0](https://github.com/laraihsan192/group04-course-registration/tree/v1.0.0) — Tagged integrated demo.
- [v0.1.0-design](https://github.com/laraihsan192/group04-course-registration/tree/v0.1.0-design) — Reviewed design for demo sign-in and course search.
- [Sign-in and course-search prototype](https://github.com/laraihsan192/group04-course-registration/tree/feature/sign-in-course-search) — Extra progress toward `v0.1.0`. Its six baseline tests passed when rerun during reconciliation.

## Contributions

The team collaborated on requirements, design, implementation, testing, and
review. The table records each member’s main contributions and the commits
credited to their GitHub account. Design discussions, joint work, and reviews
also contributed to the project.

| Team member | Main contributions | Commits |
| --- | --- | ---: |
| Lara Ihssan Toma | Defined the project scope and assumptions, drafted the requirements and development plan, and added timetable print styling. | 19 |
| Leen Munther Hasan | Designed the course and section data model and contributed to the architecture, traceability, catalog improvements, and timetable tests. | 13 |
| Leen Tawfiq Hosary | Drafted the architecture and UML use case and sequence diagrams, and contributed to catalog search and weekday timetable testing. | 14 |
| Leen Wael Albitar | Integrated sign-in and course search, registration, and timetable workflows, with automated tests and browser verification. | 32 |

Counts reflect unique non-merge commits reachable from the [audited main snapshot](https://github.com/laraihsan192/group04-course-registration/commit/e70290113b6bae5c89ac2c6ceac72eaa9e368935).
