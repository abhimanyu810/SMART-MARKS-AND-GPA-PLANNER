import unittest
from planner import *

COURSE = {
    "Quiz":   {"weight": 10, "max": 20,  "scored": 16},
    "Midsem": {"weight": 30, "max": 50,  "scored": 40},
    "Endsem": {"weight": 60, "max": 100, "scored": None},
}


class TestCourse(unittest.TestCase):
    def test_progress(self):
        self.assertEqual(weighted_progress(COURSE), (32.0, 40.0, 60.0))

    def test_current(self):
        self.assertAlmostEqual(current_percentage(COURSE), 80)

    def test_projection(self):
        self.assertAlmostEqual(projected_percentage(COURSE, {"Endsem": 75}), 77)

    def test_target_possible(self):
        status, avg = required_average_on_pending(COURSE, 80)
        self.assertEqual(status, "possible")
        self.assertAlmostEqual(avg, 80)
        self.assertEqual(marks_needed_per_component(COURSE, 80)[1], {"Endsem": 80.0})

    def test_target_states(self):
        self.assertEqual(required_average_on_pending(COURSE, 30)[0], "secured")
        self.assertEqual(required_average_on_pending(COURSE, 95)[0], "impossible")
        done = {"A": {"weight": 100, "max": 10, "scored": 5}}
        self.assertEqual(required_average_on_pending(done, 50)[0], "complete")

    def test_buffer(self):
        self.assertAlmostEqual(safety_buffer(COURSE, 80), 12)
        self.assertEqual(marks_you_can_lose(COURSE, 80)[1], {"Endsem": 20.0})
        self.assertEqual(marks_you_can_lose(COURSE, 95)[1], {})

    def test_no_division_by_zero(self):
        c = {"A": {"weight": 100, "max": 10, "scored": None}}
        with self.assertRaises(ValueError):
            current_percentage(c)


class TestValidation(unittest.TestCase):
    def test_weights_not_100(self):
        with self.assertRaises(ValueError):
            validate_components({"A": {"weight": 50, "max": 10, "scored": 1}})

    def test_score_above_max(self):
        with self.assertRaises(ValueError):
            validate_components({"A": {"weight": 100, "max": 10, "scored": 11}})

    def test_bad_max_and_weight(self):
        with self.assertRaises(ValueError):
            validate_components({"A": {"weight": 100, "max": 0, "scored": None}})
        with self.assertRaises(ValueError):
            validate_components({"A": {"weight": -5, "max": 10, "scored": None}})

    def test_valid(self):
        validate_components(COURSE)

    def test_target_out_of_range(self):
        with self.assertRaises(ValueError):
            required_average_on_pending(COURSE, 120)


class TestGrades(unittest.TestCase):
    def test_boundaries(self):
        self.assertEqual(grade_from_percentage(90), ("O", 10))
        self.assertEqual(grade_from_percentage(89.99), ("A+", 9))
        self.assertEqual(grade_from_percentage(0), ("F", 0))
        self.assertEqual(grade_from_percentage(100), ("O", 10))

    def test_next_grade(self):
        self.assertEqual(points_to_next_grade(77), ("A+", 3))
        self.assertIsNone(points_to_next_grade(95))

    def test_invalid(self):
        with self.assertRaises(ValueError):
            grade_from_percentage(101)


class TestGPA(unittest.TestCase):
    def test_sgpa(self):
        self.assertAlmostEqual(calculate_sgpa([(4, 9), (3, 8), (3, 10)]), 9.0)

    def test_cgpa(self):
        self.assertAlmostEqual(updated_cgpa(8.0, 40, 9.0, 20), 8.3333333, places=5)

    def test_required_sgpa(self):
        status, need = required_sgpa(8.0, 40, 20, 8.5)
        self.assertEqual(status, "possible")
        self.assertAlmostEqual(need, 9.5)
        self.assertEqual(required_sgpa(8.0, 40, 20, 9.5)[0], "impossible")
        self.assertEqual(required_sgpa(9.0, 40, 20, 5.0)[0], "secured")

    def test_invalid(self):
        with self.assertRaises(ValueError):
            calculate_sgpa([(0, 8)])
        with self.assertRaises(ValueError):
            calculate_sgpa([(3, 11)])


if __name__ == "__main__":
    unittest.main()
