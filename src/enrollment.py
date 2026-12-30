"""Enrollment rules. Call these operations inside a SQLite write transaction."""
from src import store


class EnrollmentRejected(Exception):
    """A rule prevented the requested enrollment change."""


class RegistrationConfirmationRequired(Exception):
    """The student needs to confirm a retake or section switch."""


def verify_prerequisites(connection, student, course):
    missing = connection.execute(
        """SELECT p.required_code, c.name
           FROM prerequisite AS p
           LEFT JOIN course AS c ON c.code = p.required_code
           WHERE p.code = ? AND p.required_code NOT IN (
               SELECT code FROM passed_course WHERE student = ?
           ) ORDER BY p.required_code""",
        (course, student),
    ).fetchall()
    if missing:
        names = ", ".join(
            f"{row['required_code']} ({row['name']})"
            if row["name"] else row["required_code"]
            for row in missing
        )
        raise EnrollmentRejected(f"Missing prerequisites: {names}.")


def check_seats(connection, section_id):
    remaining = connection.execute(
        f"SELECT {store.REMAINING} FROM section AS s WHERE s.id = ?", (section_id,)
    ).fetchone()[0]
    if remaining <= 0:
        raise EnrollmentRejected("Section is full.")


def check_conflicts(connection, student, section_id, current_id=None):
    conflict = connection.execute(
        """SELECT c.code, c.name, existing.day,
                  existing.start_time AS existing_start,
                  existing.end_time AS existing_end,
                  proposed.start_time AS proposed_start,
                  proposed.end_time AS proposed_end
           FROM meeting_time AS proposed
           JOIN meeting_time AS existing ON proposed.day = existing.day
               AND meeting_minutes(proposed.start_time) < meeting_minutes(existing.end_time)
               AND meeting_minutes(existing.start_time) < meeting_minutes(proposed.end_time)
           JOIN enrollment AS e ON e.section_id = existing.section_id
           JOIN section AS s ON s.id = e.section_id
           JOIN course AS c ON c.code = s.code
           WHERE proposed.section_id = ? AND e.student = ? AND e.section_id IS NOT ?
           ORDER BY c.code, proposed.id, existing.id LIMIT 1""",
        (section_id, student, current_id),
    ).fetchone()
    if conflict:
        raise EnrollmentRejected(
            f"Timetable conflict with {conflict['code']} {conflict['name']}. "
            f"On {conflict['day']}, the selected section meets "
            f"{conflict['proposed_start']}-{conflict['proposed_end']} and your "
            f"enrolled section meets {conflict['existing_start']}-{conflict['existing_end']}."
        )


def register(connection, student, section_id, registration_open, *,
             drop_open=False, confirm_repeat=False, switch_from=None):
    if not registration_open:
        raise EnrollmentRejected("Registration period is closed.")
    target = store.registration_choice(connection, student, section_id)
    if target is None:
        raise EnrollmentRejected("Section was not found.")
    current_id = target["current_id"]
    if current_id == section_id:
        raise EnrollmentRejected("You are already enrolled in this section. Choose another section to switch.")
    if switch_from is not None and switch_from != current_id:
        raise EnrollmentRejected("Your enrollment changed. Select the section again.")
    if current_id is not None and not drop_open:
        raise EnrollmentRejected("You can switch sections when the drop period is open.")
    verify_prerequisites(connection, student, target["code"])
    check_seats(connection, section_id)
    check_conflicts(connection, student, section_id, current_id)
    if current_id is not None:
        if switch_from is None:
            raise RegistrationConfirmationRequired
        connection.execute(
            "UPDATE enrollment SET section_id = ? WHERE student = ? AND section_id = ?",
            (section_id, student, current_id),
        )
        notify_seat_available(connection, current_id)
        message = "Section switched successfully."
    else:
        if target["passed"] and not confirm_repeat:
            raise RegistrationConfirmationRequired
        connection.execute("INSERT INTO enrollment VALUES (?, ?)", (student, section_id))
        message = "Registration successful."
    remove_seat_alert(connection, student, section_id)
    return message


def drop(connection, student, section_id, drop_open):
    if not drop_open:
        raise EnrollmentRejected("Drop period is closed.")
    deleted = connection.execute(
        "DELETE FROM enrollment WHERE student = ? AND section_id = ?",
        (student, section_id),
    )
    if not deleted.rowcount:
        raise EnrollmentRejected("You are not enrolled in this section.")
    notify_seat_available(connection, section_id)


def watch_seat(connection, student, section_id, registration_open):
    if not registration_open:
        raise EnrollmentRejected("Registration period is closed.")
    target = store.registration_choice(connection, student, section_id)
    if target is None:
        raise EnrollmentRejected("Section was not found.")
    if target["current_id"] == section_id:
        raise EnrollmentRejected("You are already enrolled in this section.")
    seats = connection.execute(
        f"SELECT {store.REMAINING} FROM section AS s WHERE s.id = ?", (section_id,)
    ).fetchone()[0]
    if seats > 0:
        raise EnrollmentRejected("This section already has an available seat. Refresh the catalog to register.")
    connection.execute(
        """INSERT INTO seat_alert (student, section_id) VALUES (?, ?)
           ON CONFLICT (student, section_id) DO UPDATE SET notified = 0""",
        (student, section_id),
    )


def remove_seat_alert(connection, student, section_id):
    connection.execute(
        "DELETE FROM seat_alert WHERE student = ? AND section_id = ?",
        (student, section_id),
    )


def notify_seat_available(connection, section_id):
    connection.execute(
        f"""UPDATE seat_alert SET notified = 1
            WHERE section_id = ? AND notified = 0
            AND EXISTS (
                SELECT 1 FROM section AS s WHERE s.id = ? AND {store.REMAINING} > 0
            )""",
        (section_id, section_id),
    )
