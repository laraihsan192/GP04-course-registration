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
        self.assertIn(b"Demo student sign-in", response.data)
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
