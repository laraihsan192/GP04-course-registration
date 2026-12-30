import tempfile
import unittest
from pathlib import Path

from src.app import create_app
from tests.form_helpers import sign_in


class SignInAndCatalogTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        app = create_app(Path(folder.name) / "test.sqlite3")
        self.client = app.test_client()

    def sign_in(self):
        return sign_in(self.client)

    def test_valid_sign_in_opens_timetable(self):
        self.assertEqual(self.sign_in().location, "/timetable")
        self.assertIn(b"My weekly timetable", self.client.get("/timetable").data)
        self.assertEqual(self.client.get("/").location, "/timetable")

    def test_invalid_sign_in(self):
        response = sign_in(self.client, password="wrong")
        self.assertIn(b"Try again", response.data)
        self.assertEqual(self.client.get("/catalog").location, "/")

    def test_catalog_requires_sign_in(self):
        self.assertEqual(self.client.get("/catalog").location, "/")

    def test_search_by_name(self):
        self.sign_in()
        response = self.client.get("/catalog", query_string={"q": "data structures"})
        self.assertIn(b"CS201", response.data)
        self.assertNotIn(b"CS101", response.data)

    def test_search_by_code_and_section_details(self):
        self.sign_in()
        response = self.client.get("/catalog", query_string={"q": "cs201"})
        for expected in (b"Data Structures", b"<td>01</td>", b"<td>02</td>",
                         b"Sunday 10:00-11:15", b"Tuesday 10:00-11:15",
                         b"<td>8</td>", b"<td>0</td>"):
            self.assertIn(expected, response.data)

    def test_empty_query_shows_all_courses(self):
        self.sign_in()
        for query in ({}, {"q": ""}, {"q": "  "}):
            with self.subTest(query=query):
                response = self.client.get("/catalog", query_string=query)
                self.assertEqual(response.status_code, 200)
                for code in (b"AI301", b"CS101", b"CS201", b"CS220", b"MATH101", b"STAT201"):
                    self.assertIn(b"<td>" + code + b"</td>", response.data)
                self.assertNotIn(b"No matching courses", response.data)

    def test_no_results(self):
        self.sign_in()
        response = self.client.get("/catalog", query_string={"q": "xyz"})
        self.assertIn(b"No matching courses", response.data)
        self.assertIn(b'href="/catalog">Show all courses</a>', response.data)

    def test_search_ignores_spaces_around_course_code(self):
        self.sign_in()
        response = self.client.get("/catalog", query_string={"q": "  CS201  "})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"<td>CS201</td>", response.data)
        self.assertNotIn(b"<td>CS101</td>", response.data)
