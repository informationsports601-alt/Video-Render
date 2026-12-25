import unittest

from studio.director import build_plan


class DirectorTests(unittest.TestCase):
    def test_plan_duration_is_distributed_exactly(self):
        plan = build_plan("A cinematic mountain journey at sunrise", duration=23)
        self.assertEqual(sum(s["duration"] for s in plan["scenes"]), 23)
        self.assertEqual(plan["scenes"][0]["start"], 0)
        self.assertEqual(plan["scenes"][-1]["end"], 23)

    def test_shohorfly_marks_verified_facts(self):
        plan = build_plan("Thailand holiday package", workflow="shohorfly",
                          verified_facts="7 days, hotel included")
        self.assertEqual(plan["project"]["workflow"], "shohorfly")
        self.assertIn("7 days", plan["verified_facts"])
        self.assertTrue(any("verified" in s["footage_prompt"].lower() or s["beat"] == "Package"
                            for s in plan["scenes"]))

    def test_rejects_invalid_duration(self):
        with self.assertRaises(ValueError):
            build_plan("A detailed video brief", duration=500)

    def test_rejects_empty_brief(self):
        with self.assertRaises(ValueError):
            build_plan("")


if __name__ == "__main__":
    unittest.main()
