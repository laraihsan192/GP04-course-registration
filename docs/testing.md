# Testing and validation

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
results, and any unverified checks in the testing record below.

## Test results

All six historical sign-in and search tests passed at the team’s PR #8 tip
(`13b6715`). The Phase 2 baseline (`c08fd6c`) passed 24 tests and a browser
walkthrough. The Phase 3 branch passed all 29 tests with Python 3.11.0.
The suite uses Flask’s HTTP test client and temporary SQLite databases.

| Test scope | Evidence |
| --- | --- |
| Sign-in and search regression | Valid and invalid sign-in, access guard, name and code matching, Unicode case folding, section details and empty results |
| Form and enrollment integration | Registration, duplicate course, unknown section, missing prerequisite, full section, named time conflict, and back-to-back acceptance |
| Boundaries and failure | Closed registration period, oversized section identifier, legacy meeting times, format validation, and forced rollback after an insert |
| Drop and timetable | Weekday and time order, empty schedules, sections awaiting meeting times, independent drop window, and exact seat release |
| Concurrent writes | One eligible student gets the last seat. Two simultaneous drops of one enrollment free only one seat. |
| Session and data isolation | Anonymous timetable and enrollment access, student-scoped queries and writes, invalid form tokens, session expiry and sign-out revocation |
| Persistence | Reopening the database preserves enrollment and existing catalog data |

The suite also covers registration for a section with times to be announced.

The [traceability matrix](traceability_matrix.md) identifies each requirement’s
design, implementation and test coverage.

A live HTTP walkthrough used two independent demo sessions. It verified the
protected timetable, meeting order, account isolation, successful drop,
exact seat restoration, and repeated-drop rejection.

## Phase 3 browser walkthrough

The walkthrough passed on commit `6266e8c` using a fresh demo database.

| Step | Observed result |
| --- | --- |
| Visit `/timetable` while signed out, then sign in and open **My timetable** | The app redirects to sign-in. The demo account shows an empty timetable. |
| Register for CS220 Section 01 first, then CS201 Section 01 | Sunday and Tuesday meetings appear in start-time order, with CS201 before CS220 and one **Drop** button per section. |
| Drop CS201 Section 01 from **My timetable** | The app confirms the drop, removes both CS201 meetings, and keeps both CS220 meetings. The CS201 seat count returns from 7 to 8. |
| Sign out and open the timetable under a second demo account | The second account shows an empty timetable while CS220 remains enrolled under the first account. |

## Interface update walkthrough

Code commit `56fddd5`, tested on 26 December 2026. A clean clone ran these commands with Python 3.12.3.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
```

All 31 tests passed. A scripted headless Chromium walkthrough (not Safari) ran the
same code at 1280 px and 375 px widths, one after the other on a disposable database.

- Invalid sign-in showed an error, and empty search and timetable states displayed.
- Full, duplicate, overlapping and missing-prerequisite requests were rejected with reasons.
- Back-to-back CS220 was accepted. The weekly grid showed Sunday and Tuesday meetings.
- Drops confirmed, and CS201 Section 01 returned to eight seats.
- Neither width scrolled sideways. Screenshots of the main states were reviewed.

Closed periods, repeated drops, student isolation and the last-seat race are covered
by the automated tests.

### Desktop Safari drop walkthrough

On commit `da3f44b`, all 31 automated tests passed again. The Safari walkthrough
used a fresh demo database.

| Step | Observed result |
| --- | --- |
| Open `/timetable` while signed out | Safari redirects to the sign-in page. |
| Register for CS220 Section 01, then CS201 Section 01 | CS201 Section 01 goes from eight available seats to seven. The weekly grid and meeting list show CS201 before CS220 on Sunday and Tuesday. |
| Drop CS201 Section 01 from **My timetable** | A success message appears. Both CS201 meetings disappear from the grid and list, and both CS220 meetings remain. |
| Return to the catalog | CS201 Section 01 has eight available seats again. |
| Sign out, then open **My timetable** under a second demo account | The second student's timetable is empty. |

Safari page zoom also showed the compact timetable layout. A physical phone and
a screen reader remain unchecked.

### Timetable landing and section switching

The full suite passed all 37 tests on the retake and section-switch update.
Desktop Safari used a fresh demo database.

| Step | Observed result |
| --- | --- |
| Sign in as the demo student | **My weekly timetable** opens first and shows an empty schedule with a link to the catalog. |
| Register for CS220 Section 01 and select **Switch section** for Section 02 | Section 01 shows **Enrolled**. The prompt identifies Section 01 as the section that would be dropped. |
| Cancel the switch | Section 01 stays enrolled. Sections 01 and 02 still show 19 and 16 available seats, respectively. |
| Reopen and confirm the switch | The app confirms the switch. Section 01 returns to 20 available seats, and Section 02 drops to 15. |
| Open **My timetable** | Only CS220 Section 02 remains, on Wednesday from 13:00 to 14:15. |

### Automated tests on `main`

The Python test suite passed on commit `24f10a3`. See the [GitHub Actions run](https://github.com/laraihsan192/group04-course-registration/actions/runs/52645273401).

### Sunday–Thursday timetable coverage

The [weekly timetable test](../tests/test_week_view.py) checks that a Thursday class appears at 10:00 and that Friday and Saturday are hidden when no classes are scheduled on those days.

### Screen and print layout regression

The full suite passed all 43 tests for the screen stylesheet restoration.
Desktop Safari used a fresh demo database. The campus illustration and
sign-in layout displayed, sign-in opened the timetable, and the catalog
identified full sections. Confirming a CS201 retake and switching from
Section 01 to Section 03 left only Section 03 in the timetable grid and table.
Safari’s A4 print preview showed the meeting table with its headings and
omitted enrollment controls and the screen grid. Drop behavior was covered
by the automated suite for this update.

### Seat availability alerts

All 46 automated tests passed. The alert tests verify that a drop or a
confirmed switch notifies only subscribed students, that a cancelled alert
stays cancelled, and that an alert is visible after signing in again. They
also check that an alert doesn't enroll the student, that registering clears
their alert, and that anonymous requests and invalid forms are rejected.

Desktop Safari verified the square sign-in illustration and the full-section
**Notify me** control. The pending alert appeared on **My timetable** and
could be cancelled there. Seat release and delivery were verified in the
automated suite.
