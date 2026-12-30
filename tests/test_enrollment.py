import re
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from src import enrollment, store
from src.app import create_app
from tests.form_helpers import csrf, sign_in


class EnrollmentTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.database = Path(folder.name) / "test.sqlite3"
        self.app = create_app(self.database)
        self.app.testing = True
        self.client = self.app.test_client()

    def student(self, username="leen"):
        client = self.app.test_client()
        self.assertEqual(sign_in(client, username, "demo-student" if username == "leen" else "demo123").status_code, 302)
        return client

    def action(self, client, path, *, form_page="/catalog", **fields):
        token = csrf(client.get(form_page))
        return client.post(path, data={"csrf": token, **fields}, follow_redirects=True)

    def records(self):
        with store.connect(self.database) as connection:
            return [tuple(row) for row in connection.execute(
                "SELECT student, section_id FROM enrollment ORDER BY student, section_id"
            )]

    def seats(self, section_id):
        with store.connect(self.database) as connection:
            return next(row["seats"] for row in store.search(connection, "") if row["id"] == section_id)

    def race(self, first, second):
        start = Barrier(2, timeout=5)

        def run(client, path, token):
            start.wait()
            return client.post(path, data={"csrf": token}, follow_redirects=True).data

        with ThreadPoolExecutor(max_workers=2) as workers:
            jobs = [
                workers.submit(run, client, path, csrf(client.get("/catalog")))
                for client, path in (first, second)
            ]
            return [job.result(timeout=15) for job in jobs]

    def test_register_updates_seat_count(self):
        client = self.student("S1002")
        response = self.action(client, "/register/1")
        self.assertIn(b"Registration successful.", response.data)
        self.assertIn(b"Data Structures", response.data)
        self.assertEqual(self.seats(1), 7)
        self.assertEqual(self.records(), [("S1002", 1)])

    def test_repeat_shows_prior_pass_and_waits_for_confirmation(self):
        client = self.student()
        prompt = self.action(client, "/register/1", q="cs201")
        self.assertIn("You’ve taken this course before.", prompt.get_data(as_text=True))
        self.assertIn(b"Repeat course", prompt.data)
        self.assertIn(b'href="/catalog?q=cs201">Cancel</a>', prompt.data)
        self.assertEqual((self.records(), self.seats(1)), ([], 8))
        self.assertNotIn(b"Repeat course", client.get("/catalog?q=cs201").data)
        self.assertNotIn(b"Repeat course", self.student("S1002").get("/catalog?confirm=1").data)

        confirmed = self.action(client, "/register/1", q="cs201", confirm_repeat="yes")
        self.assertIn(b"Registration successful.", confirmed.data)
        self.assertEqual(self.seats(1), 7)
        self.assertEqual(self.records(), [("leen", 1)])

    def test_repeat_confirmation_rechecks_available_seats(self):
        client = self.student()
        self.assertIn(b"Repeat course", self.action(client, "/register/1").data)
        with store.connect(self.database) as connection:
            connection.execute("UPDATE section SET sample_enrolled = capacity WHERE id = 1")
        response = self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"Section is full.", response.data)
        self.assertEqual((self.records(), self.seats(1)), ([], 0))

    def test_existing_database_with_completion_term_does_not_display_it(self):
        with store.connect(self.database) as connection:
            connection.execute("ALTER TABLE passed_course ADD COLUMN completed_term TEXT")
            connection.execute("UPDATE passed_course SET completed_term = 'Private demo term'")
        client = create_app(self.database).test_client()
        sign_in(client)
        page = self.action(client, "/register/1")
        self.assertIn("You’ve taken this course before.", page.get_data(as_text=True))
        self.assertNotIn(b"Private demo term", page.data)
        confirmed = self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"Registration successful.", confirmed.data)

    def test_missing_prerequisite_changes_no_records(self):
        client = self.student("S1003")
        response = self.action(client, "/register/1", q="cs201")
        self.assertIn(b"Missing prerequisites: CS101 (Programming I).", response.data)
        self.assertIn(b'value="cs201"', response.data)
        self.assertEqual((self.records(), self.seats(1)), ([], 8))

    def test_full_section_changes_no_records(self):
        client = self.student()
        self.assertIn(b"Section is full.", self.action(client, "/register/2").data)
        self.assertEqual((self.records(), self.seats(2)), ([], 0))

    def test_same_day_overlap_and_back_to_back_classes(self):
        client = self.student()
        self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"Timetable conflict with CS201 Data Structures.", self.action(client, "/register/6").data)
        self.assertIn(b"Registration successful.", self.action(client, "/register/7").data)
        self.assertEqual(self.records(), [("leen", 1), ("leen", 7)])

    def test_legacy_meeting_times_detect_overlap_and_are_normalized_on_restart(self):
        legacy_database = self.database.with_name("legacy.sqlite3")
        with sqlite3.connect(legacy_database) as connection:
            connection.execute("""CREATE TABLE meeting_time (
                id INTEGER PRIMARY KEY, section_id INTEGER NOT NULL REFERENCES section(id),
                day TEXT NOT NULL, start_time TEXT NOT NULL, end_time TEXT NOT NULL,
                CHECK (start_time < end_time)
            )""")
        app = create_app(legacy_database)
        with store.connect(legacy_database) as connection:
            connection.execute("INSERT INTO course VALUES ('ART202', 'Drawing')")
            connection.execute("INSERT INTO section VALUES (8, 'ART202', '01', 5, 0)")
            connection.execute("INSERT INTO meeting_time VALUES (81, 8, 'Wednesday', '9:30', '9:45')")
        client = app.test_client()
        sign_in(client)
        self.assertIn(b"Registration successful.", self.action(client, "/register/3", confirm_repeat="yes").data)
        self.assertIn(b"Timetable conflict with CS101", self.action(client, "/register/8").data)
        create_app(legacy_database)
        with store.connect(legacy_database) as connection:
            times = connection.execute(
                "SELECT start_time, end_time FROM meeting_time WHERE id = 81"
            ).fetchone()
            self.assertEqual(tuple(times), ("09:30", "09:45"))
            self.assertEqual([row[0] for row in connection.execute(
                "SELECT section_id FROM enrollment"
            )], [3])

    def test_new_catalog_rejects_noncanonical_meeting_times(self):
        with store.connect(self.database) as connection:
            with self.assertRaises(sqlite3.IntegrityError):
                connection.execute("INSERT INTO meeting_time VALUES (81, 3, 'Wednesday', '9:30', '9:45')")

    def test_search_casefolds_accented_titles(self):
        with store.connect(self.database) as connection:
            connection.execute("INSERT INTO course VALUES ('ART202', 'Économie appliquée')")
            connection.execute("INSERT INTO section VALUES (8, 'ART202', '01', 5, 0)")
        response = self.student().get("/catalog", query_string={"q": "éConOMIe"})
        self.assertIn(b"ART202", response.data)

    def test_section_without_scheduled_meetings_can_be_registered(self):
        with store.connect(self.database) as connection:
            connection.execute("INSERT INTO course VALUES ('LAB210', 'Project Lab')")
            connection.execute("INSERT INTO section VALUES (8, 'LAB210', '01', 10, 0)")
        client = self.student()
        self.assertIn(b"To be announced", client.get("/catalog?q=LAB210").data)
        page = self.action(client, "/register/8").data
        self.assertIn(b"To be announced", page)
        self.assertIn(b"LAB210", page)
        self.assertEqual(self.records(), [("leen", 8)])

    def test_timetable_orders_meetings_and_lists_unscheduled_sections_last(self):
        with store.connect(self.database) as connection:
            connection.execute("INSERT INTO course VALUES ('LAB210', 'Project Lab')")
            connection.execute("INSERT INTO section VALUES (8, 'LAB210', '01', 10, 0)")
        client = self.student()
        for section in (8, 7, 1):
            response = self.action(client, f"/register/{section}", confirm_repeat="yes")
            self.assertIn(b"Registration successful.", response.data)
        page = client.get("/timetable").get_data(as_text=True)
        meetings = re.findall(r"<td>(Sunday|Tuesday)</td>\s*<td>([^<]+)</td>", page)
        self.assertEqual(meetings, [
            ("Sunday", "10:00–11:15"), ("Sunday", "11:15–12:30"),
            ("Tuesday", "10:00–11:15"), ("Tuesday", "11:15–12:30"),
        ])
        self.assertGreater(page.index("To be announced"), page.rindex("11:15–12:30"))
        self.assertEqual(page.count('aria-label="Drop CS201 section 01"'), 1)
        self.assertIn('aria-label="Drop LAB210 section 01"', page)

    def test_drop_clears_the_timetable_and_releases_one_seat(self):
        client = self.student()
        self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"Data Structures", client.get("/timetable").data)
        dropped = self.action(client, "/drop/1", form_page="/timetable").data
        self.assertIn(b"Section dropped successfully.", dropped)
        self.assertIn(b"You have no enrolled classes.", dropped)
        self.assertNotIn(b"Data Structures", dropped)
        self.assertEqual((self.records(), self.seats(1)), ([], 8))
        repeated = self.action(client, "/drop/1", form_page="/timetable").data
        self.assertIn(b"You are not enrolled in this section.", repeated)
        self.assertEqual((self.records(), self.seats(1)), ([], 8))

    def test_registration_and_drop_periods_are_independent(self):
        drop_closed = create_app(self.database, registration_open=True, drop_open=False)
        client = drop_closed.test_client()
        sign_in(client)
        self.assertIn(b"Registration successful.", self.action(client, "/register/1", confirm_repeat="yes").data)
        denied = self.action(client, "/drop/1", form_page="/timetable").data
        self.assertIn(b"Drop period is closed.", denied)
        self.assertEqual((self.records(), self.seats(1)), ([("leen", 1)], 7))

        registration_closed = create_app(self.database, registration_open=False, drop_open=True)
        client = registration_closed.test_client()
        sign_in(client)
        dropped = self.action(client, "/drop/1", form_page="/timetable").data
        self.assertIn(b"Section dropped successfully.", dropped)
        self.assertEqual((self.records(), self.seats(1)), ([], 8))

    def test_seat_alert_survives_sign_in_and_is_private_after_drop(self):
        holder = self.student()
        watcher = self.student("S1002")
        other = self.student("S1003")
        self.action(holder, "/register/5")
        self.assertIn(b"Notify me", watcher.get("/catalog?q=STAT201").data)
        watched = self.action(watcher, "/seat-alert/5", q="STAT201").data
        self.assertIn(b"Seat alert saved", watched)
        self.assertIn(b"Seat alert on", watched)
        self.action(watcher, "/seat-alert/5")
        self.assertIn(b"Waiting for a seat to open.", watcher.get("/timetable").data)

        self.action(holder, "/drop/5", form_page="/timetable")
        self.action(watcher, "/logout", form_page="/timetable")
        watcher = self.student("S1002")
        alerts = watcher.get("/timetable").data
        self.assertEqual(alerts.count(b"A seat opened."), 1)
        self.assertNotIn(b"A seat opened.", other.get("/timetable").data)
        self.assertEqual(self.records(), [])
        self.assertEqual(self.seats(5), 1)
        registered = self.action(watcher, "/register/5").data
        self.assertIn(b"Registration successful.", registered)
        self.assertNotIn(b"A seat opened.", watcher.get("/timetable").data)

    def test_switch_releases_seat_alert_and_cancelled_watch_stays_cancelled(self):
        with store.connect(self.database) as connection:
            connection.execute("UPDATE section SET capacity = 1 WHERE id = 7")
        holder = self.student()
        watcher = self.student("S1002")
        cancelled = self.student("S1003")
        self.action(holder, "/register/7")
        for student in (watcher, cancelled):
            self.action(student, "/seat-alert/7")
        removed = self.action(cancelled, "/seat-alert/7/remove", form_page="/timetable").data
        self.assertIn(b"Seat alert removed.", removed)
        self.action(holder, "/register/81")
        self.assertIn(b"Waiting for a seat to open.", watcher.get("/timetable").data)
        switched = self.action(holder, "/register/81", switch_from="7").data
        self.assertIn(b"Section switched successfully.", switched)
        self.assertIn(b"A seat opened.", watcher.get("/timetable").data)
        self.assertNotIn(b"A seat opened.", cancelled.get("/timetable").data)
        self.assertEqual(self.records(), [("leen", 81)])

    def test_seat_watch_rejects_open_section_and_uses_authenticated_form(self):
        watcher = self.student("S1002")
        self.assertEqual(watcher.post("/seat-alert/2").status_code, 400)
        anonymous = self.app.test_client()
        token = csrf(anonymous.get("/"))
        response = anonymous.post("/seat-alert/2", data={"csrf": token})
        self.assertEqual((response.status_code, response.location), (303, "/"))
        rejected = self.action(watcher, "/seat-alert/5", q="STAT201").data
        self.assertIn(b"already has an available seat", rejected)
        self.assertNotIn(b"Waiting for a seat to open.", watcher.get("/timetable").data)

    def test_timetable_and_drop_are_scoped_to_the_signed_in_student(self):
        first = self.student()
        second = self.student("S1002")
        self.action(first, "/register/1", confirm_repeat="yes")
        self.action(second, "/register/3", confirm_repeat="yes")
        own = second.get("/timetable?student=leen").data
        self.assertIn(b"Programming I", own)
        self.assertNotIn(b"Data Structures", own)
        denied = self.action(second, "/drop/1", form_page="/timetable", student="leen").data
        self.assertIn(b"You are not enrolled in this section.", denied)
        self.assertEqual(self.records(), [("S1002", 3), ("leen", 1)])

    def test_concurrent_drops_release_only_one_seat(self):
        first, second = self.student(), self.student()
        self.action(first, "/register/5")
        self.assertEqual(self.seats(5), 0)
        results = self.race((first, "/drop/5"), (second, "/drop/5"))
        self.assertEqual(sum(b"Section dropped successfully." in page for page in results), 1)
        self.assertEqual(sum(b"You are not enrolled in this section." in page for page in results), 1)
        self.assertEqual((self.records(), self.seats(5)), ([], 1))

    def test_duplicate_section_is_rejected_and_switch_requires_confirmation(self):
        client = self.student()
        self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"already enrolled in this section", self.action(client, "/register/1").data)
        prompt = self.action(client, "/register/80")
        self.assertIn(b"Switch sections", prompt.data)
        self.assertIn(b"Section 01", prompt.data)
        self.assertNotIn(b"Repeat course", prompt.data)
        self.assertEqual((self.records(), self.seats(1), self.seats(80)), ([("leen", 1)], 7, 15))
        confirmed = self.action(client, "/register/80", switch_from="1")
        self.assertIn(b"Section switched successfully.", confirmed.data)
        self.assertEqual((self.records(), self.seats(1), self.seats(80)), ([("leen", 80)], 8, 14))

    def test_failed_switch_keeps_current_section(self):
        client = self.student()
        self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"Switch sections", self.action(client, "/register/80").data)
        self.action(client, "/register/7")
        self.assertIn(b"Timetable conflict with CS220", self.action(client, "/register/80", switch_from="1").data)
        self.assertEqual(self.records(), [("leen", 1), ("leen", 7)])
        self.assertEqual((self.seats(1), self.seats(80)), (7, 15))

    def test_cancelling_switch_keeps_current_enrollment_and_seats(self):
        client = self.student()
        self.action(client, "/register/7")
        search = "/catalog?q=CS220"
        prompt = self.action(client, "/register/81", q="CS220")
        self.assertIn(b'href="/catalog?q=CS220">Cancel</a>', prompt.data)

        cancelled = client.get(search)
        self.assertIn(b'value="CS220"', cancelled.data)
        self.assertNotIn(b"Switching to Section 02 will drop", cancelled.data)
        self.assertEqual(self.records(), [("leen", 7)])
        self.assertEqual((self.seats(7), self.seats(81)), (19, 16))

    def test_catalog_offers_section_switch_only_to_enrolled_student(self):
        client = self.student()
        self.action(client, "/register/7")
        catalog = client.get("/catalog?q=CS220").data
        self.assertIn(b'class="enrolled-tag">Enrolled', catalog)
        self.assertIn(b'aria-label="Switch to CS220 section 02"', catalog)
        self.assertNotIn(b'aria-label="Register for CS220 section 01"', catalog)

        other_catalog = self.student("S1002").get("/catalog?q=CS220").data
        self.assertNotIn(b'aria-label="Switch to CS220', other_catalog)
        self.assertIn(b'aria-label="Register for CS220 section 01"', other_catalog)

        prompt = self.action(client, "/register/81", q="CS220")
        self.assertIn(b"Switching to Section 02 will drop your current section.", prompt.data)
        self.assertEqual((self.records(), self.seats(7), self.seats(81)), ([("leen", 7)], 19, 16))
        confirmed = self.action(client, "/register/81", q="CS220", switch_from="7")
        self.assertIn(b"Section switched successfully.", confirmed.data)
        self.assertEqual((self.records(), self.seats(7), self.seats(81)), ([("leen", 81)], 20, 15))
        timetable = client.get("/timetable").get_data(as_text=True)
        self.assertIn('aria-label="Drop CS220 section 02"', timetable)
        self.assertIn("13:00–14:15", timetable)
        self.assertNotIn('aria-label="Drop CS220 section 01"', timetable)
        self.assertNotIn("11:15–12:30", timetable)

    def test_closed_drop_period_prevents_replacing_a_section(self):
        app = create_app(self.database, drop_open=False)
        client = app.test_client()
        sign_in(client)
        self.action(client, "/register/1", confirm_repeat="yes")
        self.assertIn(b"when the drop period is open.", self.action(client, "/register/80", switch_from="1").data)
        self.assertEqual(self.records(), [("leen", 1)])

    def test_missing_and_out_of_range_section(self):
        client = self.student()
        self.assertIn(b"Section was not found.", self.action(client, "/register/999").data)
        self.assertEqual(self.action(client, f"/register/{2**63}").status_code, 404)
        self.assertEqual(self.records(), [])

    def test_closed_registration_preserves_existing_enrollment(self):
        self.action(self.student(), "/register/1", confirm_repeat="yes")
        closed = create_app(self.database, registration_open=False)
        client = closed.test_client()
        sign_in(client)
        self.assertIn(b"Registration period is closed.", self.action(client, "/register/5").data)
        self.assertEqual(self.records(), [("leen", 1)])

    def test_last_seat_with_two_sign_ins(self):
        result = self.race(
            (self.student(), "/register/5"), (self.student("S1002"), "/register/5"),
        )
        self.assertEqual(sum(b"Registration successful." in page for page in result), 1)
        self.assertEqual(sum(b"Section is full." in page for page in result), 1)
        self.assertEqual((len(self.records()), self.seats(5)), (1, 0))

    def test_signed_in_student_cannot_register_for_another_student(self):
        self.action(self.student(), "/register/1", confirm_repeat="yes")
        other = self.student("S1002")
        self.assertIn(b"Registration successful.", self.action(other, "/register/5", student="leen").data)
        self.assertEqual(self.records(), [("S1002", 5), ("leen", 1)])

    def test_anonymous_operations_require_authenticated_session(self):
        token = csrf(self.client.get("/"))
        self.assertEqual(self.client.get("/timetable").location, "/")
        for path in ("/register/1", "/drop/1"):
            response = self.client.post(path, data={"csrf": token})
            self.assertEqual((response.status_code, response.location), (303, "/"))
        self.assertEqual(self.records(), [])

    def test_all_posts_require_csrf(self):
        self.assertEqual(self.client.post("/", data={"username": "leen", "password": "demo-student"}).status_code, 400)
        client = self.student()
        for path in ("/register/1", "/drop/1", "/logout"):
            self.assertEqual(client.post(path, data={"csrf": "incorrect"}).status_code, 400)
        self.assertEqual(self.records(), [])

    def test_logout_revokes_session_and_expiry_is_enforced_server_side(self):
        client = self.student()
        response = self.action(client, "/logout")
        self.assertIn(b"<h1>Student sign-in</h1>", response.data)
        self.assertNotIn(b"demo-student", response.data)
        with store.connect(self.database) as connection:
            self.assertEqual(connection.execute("SELECT COUNT(*) FROM login_session").fetchone()[0], 0)
        client = self.student()
        with store.connect(self.database) as connection:
            connection.execute("UPDATE login_session SET expires = 0")
        self.assertEqual(client.get("/catalog").location, "/")

    def test_write_transaction_rolls_back_unexpected_error_after_insert(self):
        client = self.student()
        original = enrollment.register

        def register_then_fail(*args, **kwargs):
            original(*args, **kwargs)
            raise RuntimeError("simulated failure")

        with patch("src.enrollment.register", side_effect=register_then_fail):
            with self.assertRaisesRegex(RuntimeError, "simulated failure"):
                self.action(client, "/register/1", confirm_repeat="yes")
        self.assertEqual((self.records(), self.seats(1)), ([], 8))

    def test_reopening_database_preserves_catalog_and_enrollment(self):
        self.action(self.student(), "/register/1", confirm_repeat="yes")
        with sqlite3.connect(self.database) as connection:
            connection.execute("UPDATE course SET name = ? WHERE code = ?", ("Updated title", "CS201"))
        create_app(self.database)
        self.assertEqual(self.records(), [("leen", 1)])
        self.assertIn(b"Updated title", self.student().get("/catalog?q=CS201").data)
