# SPDX-License-Identifier: Apache-2.0
import copy
import unittest

from helpers import fired, v
from rule_cases import CASES


class RuleTests(unittest.TestCase):
    def test_each_case(self):
        for rule, level, label, record in CASES:
            with self.subTest(rule=rule, label=label):
                before = copy.deepcopy(record)
                found = fired(record, rule)
                if level is None:
                    self.assertEqual(found, [])
                else:
                    self.assertIn(level, [f["level"] for f in found])
                    if level == "ERROR":
                        self.assertFalse(v.validate_record(record)["valid"])
                self.assertEqual(record, before, "the validator changed its input")

    def test_every_rule_and_level_is_covered(self):
        """Prints the coverage table. R-FILE is covered in test_files_and_cli."""
        lines = ["", "%-23s %-15s %6s %6s" % ("rule", "levels", "fires", "quiet")]
        for rule, (levels, _, _, _) in v.RULES.items():
            if rule == "R-FILE":
                lines.append("%-23s %-15s %13s" % (rule, "ERROR", "file tests"))
                continue
            entries = [level for r, level, _, _ in CASES if r == rule]
            fires = [level for level in entries if level]
            quiet = len(entries) - len(fires)
            lines.append("%-23s %-15s %6d %6d"
                         % (rule, "/".join(levels), len(fires), quiet))
            self.assertEqual(set(fires), set(levels), rule)
            self.assertGreater(quiet, 0, rule)
        self.assertLessEqual({r for r, _, _, _ in CASES}, set(v.RULES))
        print("\n".join(lines))


if __name__ == "__main__":
    unittest.main()
