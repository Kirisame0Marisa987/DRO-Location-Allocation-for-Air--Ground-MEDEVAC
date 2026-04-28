"""L0 tests: unittest feedback parser."""

import unittest

import tests  # noqa: F401

from medevac_loc.testing.feedback import _parse_unittest_output


class TestFeedbackParser(unittest.TestCase):
    def test_parse_ok_output(self):
        parsed = _parse_unittest_output(
            "...\nRan 9 tests in 0.003s\n\nOK\n"
        )
        self.assertEqual(parsed["tests_run"], 9)
        self.assertEqual(parsed["failures"], 0)
        self.assertEqual(parsed["errors"], 0)
        self.assertEqual(parsed["skipped"], 0)

    def test_parse_failed_output(self):
        parsed = _parse_unittest_output(
            "...\nRan 12 tests in 0.1s\n\nFAILED (failures=2, errors=1, skipped=3)\n"
        )
        self.assertEqual(parsed["tests_run"], 12)
        self.assertEqual(parsed["failures"], 2)
        self.assertEqual(parsed["errors"], 1)
        self.assertEqual(parsed["skipped"], 3)

    def test_parse_ok_with_skips(self):
        parsed = _parse_unittest_output(
            "...\nRan 6 tests in 0.02s\n\nOK (skipped=4)\n"
        )
        self.assertEqual(parsed["tests_run"], 6)
        self.assertEqual(parsed["skipped"], 4)


if __name__ == "__main__":
    unittest.main()
