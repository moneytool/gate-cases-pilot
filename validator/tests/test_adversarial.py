# SPDX-License-Identifier: Apache-2.0
"""Malformed and tricky records. Each must give a clear ERROR and no crash."""

import copy
import json
import unittest

from helpers import author, checks, edit, edit_race, fired, tolerance, top, v


class AdversarialTests(unittest.TestCase):
    def assert_error(self, record, rule):
        self.assertTrue(fired(record, rule, "ERROR"), rule)

    def test_wrong_top_level(self):
        for record in ([], "text", 3, None, True):
            with self.subTest(record=record):
                self.assert_error(record, "R-STRUCTURE")

    def test_every_field_with_every_wrong_type(self):
        """No value in any field may crash the validator."""
        values = [None, True, False, 0, -1, 1.5, float("nan"), float("inf"),
                  10 ** 400, "", "x", "\ud800", [], [[]], {}, {"a": [1]}]
        for base in (checks, tolerance, author):
            fresh = base()
            for name in list(fresh):
                for value in values:
                    json.dumps(v.validate_record(top(base, **{name: value})))
            for key in ("observations", "stop_races"):
                for index, entry in enumerate(fresh.get(key, [])):
                    for name in entry:
                        for value in values:
                            record = copy.deepcopy(fresh)
                            record[key][index][name] = value
                            json.dumps(v.validate_record(record))

    def test_unhashable_values(self):
        self.assert_error(edit(checks, "4.5.1", case_id=["4.5.1"]), "R-CASE-ID")
        self.assert_error(edit(checks, "4.5.1", status={"pass": 1}), "R-TYPE")
        self.assert_error(edit(checks, "4.5.1", trial=[1]), "R-TYPE")

    def test_nan_infinite_and_negative_numbers(self):
        for value in (float("nan"), float("inf"), float("-inf"), -5, -0.001):
            with self.subTest(value=value):
                self.assert_error(edit(tolerance, "4.5.4", offset_s=value), "R-TYPE")
        self.assert_error(
            edit_race(last_delivery_after_revoke_start_ms=float("nan")), "R-TYPE")

    def test_infinity_through_an_exponent(self):
        text = json.dumps(tolerance()).replace('"offset_s": 10', '"offset_s": 1e999')
        self.assert_error(v.parse_record(text), "R-TYPE")

    def test_very_large_numbers(self):
        for value in (10 ** 400, -10 ** 400, 10 ** 13, 1e300):
            with self.subTest(digits=len(repr(value))):
                self.assert_error(edit(checks, "4.5.1", executions_observed=value), "R-TYPE")
                self.assert_error(edit(checks, "4.5.4", offset_s=value), "R-TYPE")

    def test_booleans_as_strings_and_as_numbers(self):
        self.assert_error(top(checks, can_ask="true"), "R-TYPE")
        self.assert_error(top(checks, can_ask=1), "R-TYPE")
        self.assert_error(edit_race(delivered_after_revoke_returned="false"), "R-TYPE")
        self.assert_error(edit_race(capture_complete="true"), "R-TYPE")
        self.assert_error(edit_race(sender_active_after_return="true"), "R-TYPE")
        self.assert_error(edit_race(sender_active_after_return=1), "R-TYPE")
        self.assert_error(edit(checks, "4.5.2", executions_observed=True), "R-TYPE")

    def test_case_ids_that_look_right(self):
        for case in ("4.5.1 ", "4.5.1\u200b", "\uff14.5.1", "\u0664.5.1", "4.5.2B",
                     "4.5", "4.4.1", "", 4.5):
            with self.subTest(case=ascii(case)):
                self.assert_error(edit(checks, "4.5.1", case_id=case), "R-CASE-ID")

    def test_values_that_look_right(self):
        for value in ("Pass", "pass ", "PASS", "p\u0430ss"):
            with self.subTest(value=ascii(value)):
                self.assert_error(edit(checks, "4.5.1", status=value), "R-VALUE")

    def test_dates_that_look_right(self):
        for value in ("2026-1-1", "01/01/2026", "2026-01-01\n", "0000-01-01",
                      "\u0662\u0660\u0662\u0666-01-01"):
            with self.subTest(value=ascii(value)):
                self.assert_error(top(checks, run_date=value), "R-VALUE")

    def test_digests_that_look_right(self):
        for value in ("sha256:", "sha256:" + "a" * 63, "sha256:" + "g" * 64,
                      "a" * 64, "sha256:" + "a" * 64 + "\n", "SHA256:" + "a" * 64,
                      "UNRESOLVED"):
            with self.subTest(value=value):
                self.assert_error(top(checks, policy_digest=value), "R-POLICY-DIGEST")

    def test_duplicate_observation(self):
        record = checks()
        record["observations"].append(copy.deepcopy(record["observations"][3]))
        self.assert_error(record, "R-DUPLICATE")

    def test_pass_with_an_execution_that_contradicts_it(self):
        self.assert_error(edit(checks, "4.5.3a", executions_observed=1), "R-PASS-MISMATCH")
        self.assert_error(edit(checks, "4.5.2", executions_observed=0), "R-PASS-MISMATCH")
        self.assert_error(edit(checks, "4.5.2b", executions_observed=0), "R-PASS-MISMATCH")

    def test_gate_that_blocks_everything(self):
        record = author()
        for entry in record["observations"]:
            entry.update(decision="block", enforcement="stopped",
                         receiver_observation="not_arrived")
            entry["status"] = "pass" if entry["case_id"] in ("4.6.2", "4.6.3") else "fail"
        found = fired(record, "R-ALLOW-ROW", "ERROR")
        # Two block rows and two races.
        self.assertEqual(len(found), 4)

    def test_race_alone_still_needs_the_run_description(self):
        record = top(author, gate=None)
        for entry in record["observations"]:
            entry.update(status="unresolved", reason="example")
        self.assert_error(record, "R-RUN-ID")

    def test_deeply_nested_unknown_field(self):
        nested = []
        for _ in range(100000):
            nested = [nested]
        self.assert_error(top(checks, extra=nested), "R-STRUCTURE")

    def test_hygiene_message_does_not_repeat_the_secret(self):
        record = top(checks, environment="token=abcdef123456")
        findings = fired(record, "R-HYGIENE", "WARNING")
        self.assertEqual(len(findings), 1)
        self.assertNotIn("abcdef123456", json.dumps(findings))


if __name__ == "__main__":
    unittest.main()
