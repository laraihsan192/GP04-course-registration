import unittest

from src.app import week_grid


def meeting(day, start, end):
    minute = None if start is None else int(start[:2]) * 60 + int(start[3:])
    return {"code": "CS1", "number": "01", "day": day, "start_time": start,
            "end_time": end, "start_minute": minute}


class WeekGridTests(unittest.TestCase):
    def test_empty_and_unscheduled_have_no_grid(self):
        self.assertIsNone(week_grid([]))
        self.assertIsNone(week_grid([meeting(None, None, None)]))

    def test_early_and_late_meetings_stay_inside_grid(self):
        week = week_grid([meeting("Sunday", "07:30", "08:45"), meeting("Saturday", "20:00", "21:15")])
        self.assertEqual(week["days"][-1]["name"], "Saturday")
        self.assertEqual(len(week["days"]), 6)
        for day in week["days"]:
            for block in day["blocks"]:
                self.assertGreaterEqual(block["top"], 0)
                self.assertLessEqual(block["top"] + block["height"], week["height"])


    def test_weekday_timetable_hides_weekend_columns(self):
        week = week_grid([meeting("Thursday", "10:00", "11:15")])

        self.assertEqual(
            [day["name"] for day in week["days"]],
            ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday"],
        )
        self.assertEqual(week["days"][-1]["blocks"][0]["start"], "10:00")

 
    def test_unscheduled_class_does_not_change_week_grid(self):
        scheduled = meeting("Sunday", "10:00", "11:15")
        unscheduled = meeting(None, None, None)

        self.assertEqual(
            week_grid([scheduled, unscheduled]),
            week_grid([scheduled]),
        )

    def test_back_to_back_classes_do_not_overlap_in_grid(self):
        week = week_grid([
            meeting("Sunday", "10:00", "11:15"),
            meeting("Sunday", "11:15", "12:30"),
        ])
        first, second = week["days"][0]["blocks"]

        self.assertEqual(first["top"] + first["height"], second["top"])
