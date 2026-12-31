# University Course Registration System

**Group 04 · Section 2**  
**Course** — Software Engineering (CS13477), PSUT  
**Instructor** — Dr. Samer El Kababji

## Group information

- Lara Ihssan Toma 20230811
- Leen Munther Hasan 20230333
- Leen Tawfiq Hosary 20230622
- Leen Wael Albitar 20230147

## Project overview

Students can sign in, search the course catalog, compare sections, register,
view their weekly timetable, and drop sections. Registration checks prerequisites,
seat availability, and timetable conflicts. The demo uses fictional records and
separate registration and drop periods.

The final release adds retake confirmation, section switching, in-app seat
alerts, and a printable timetable. It uses Python, Flask, Jinja, and SQLite.
The design uses PlantUML, and the team uses Python's unittest and GitHub
Actions to verify changes.

[Run the app and try the workflows](docs/testing.md#run-locally).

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

| Checkpoint | Scope |
| --- | --- |
| [v0.1.0-design](https://github.com/laraihsan192/group04-course-registration/tree/v0.1.0-design) | Sign-in, catalog search, and the course data model. |
| [v0.1.0](https://github.com/laraihsan192/group04-course-registration/tree/v0.1.0) | Working demo sign-in and search by course code or title. |
| [v0.2.0-design](https://github.com/laraihsan192/group04-course-registration/tree/v0.2.0-design) | Registration flow and checks for prerequisites, seats, and clashes. |
| [v0.2.0](https://github.com/laraihsan192/group04-course-registration/tree/v0.2.0) | Working registration with transaction-protected enrollment. |
| [v0.3.0-design](https://github.com/laraihsan192/group04-course-registration/tree/v0.3.0-design) | Drop and personal timetable flows. |
| [v0.3.0](https://github.com/laraihsan192/group04-course-registration/tree/v0.3.0) | Working drop, seat release, and weekly timetable. |
| [v1.0.0](https://github.com/laraihsan192/group04-course-registration/tree/v1.0.0) | Final integrated release with retakes, switching, seat alerts, responsive layouts, and printing. |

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
| Leen Wael Albitar | Integrated sign-in and course search, registration, and timetable workflows, with automated tests and browser verification. | 35 |

Counts reflect unique commits on `main` through the Assessment 2 README update, excluding merge commits.
