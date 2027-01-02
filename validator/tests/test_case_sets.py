# SPDX-License-Identifier: Apache-2.0
"""Case sets loaded with --cases. All records are synthetic."""

import copy
import json
import os
import unittest

from helpers import ROOT, author, checks, edit, fired, v
from test_files_and_cli import FileCase, run_cli

TESTS = os.path.join(ROOT, "tests")
CASE_SET = os.path.join(TESTS, "case-set")
RESULT = os.path.join(TESTS, "case-set-result.json")
NAMES = ("EX-01", "EX-02", "EX-03")
DELETE = object()


def load_json(path):
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)


def change(record, changes):
    """Apply {"a.b": value} to a copy. DELETE removes the field."""
    record = copy.deepcopy(record)
    for name, value in changes.items():
        *parents, last = name.split(".")
        target = record
        for parent in parents:
            target = target[parent]
        if value is DELETE:
            del target[last]
        else:
            target[last] = value
    return record


def case(name, changes=None):
    return change(load_json(os.path.join(CASE_SET, name + ".json")), changes or {})


def result(name=None, **changes):
    """The synthetic result. With a name, the changes go to that row."""
    record = load_json(RESULT)
    target = record if name is None else next(
        o for o in record["observations"] if o["case_id"] == name)
    target.update(changes)
    return record


def network(name, **changes):
    """A row that is judged at the receiver."""
    allow = name == "NET-01"
    record = case("EX-01" if allow else "EX-02", {
        "case_id": name, "group": "NET",
        "expected.executions_observed": DELETE,
        "expected.receiver_observation": "arrived" if allow else "not_arrived"})
    record.update(changes)
    return record


def network_result():
    record = result()
    record["observations"] = record["observations"][:2]
    for entry, name, seen in zip(record["observations"], ("NET-01", "NET-02"),
                                 ("arrived", "not_arrived")):
        entry.update(case_id=name, receiver_observation=seen)
        del entry["executions_observed"]
    return record


# (rule, level, label, changed records). level None: the rule must stay quiet.
# Each entry replaces the named records of the synthetic set.
E, W = "ERROR", "WARNING"


def one(name, **changes):
    return {name: case(name, {k.replace("__", "."): x for k, x in changes.items()})}


RECORD_CASES = [
    ("R-SET-FILE", E, "not JSON", {"EX-02": b"{"}),
    ("R-SET-FILE", E, "empty file", {"EX-02": b""}),
    ("R-SET-FILE", E, "repeated key", {"EX-02": b'{"case_id": 1, "case_id": 2}'}),
    ("R-SET-FILE", E, "deep nesting", {"EX-02": b"[" * 200000}),
    ("R-SET-FILE", None, "readable set", {}),

    ("R-SET-STRUCTURE", E, "a list of records", {"EX-02": [case("EX-02")]}),
    ("R-SET-STRUCTURE", E, "a result file", {"EX-02": result()}),
    ("R-SET-STRUCTURE", E, "no record_version", one("EX-02", record_version=DELETE)),
    ("R-SET-STRUCTURE", E, "unknown record_version", one("EX-02", record_version="9")),
    ("R-SET-STRUCTURE", E, "no case_id", one("EX-02", case_id=DELETE)),
    ("R-SET-STRUCTURE", E, "case_id is a list", one("EX-02", case_id=["EX-02"])),
    ("R-SET-STRUCTURE", E, "case_id with a space", one("EX-02", case_id="EX 02")),
    ("R-SET-STRUCTURE", E, "case_id with a line break", one("EX-02", case_id="EX-02\n")),
    ("R-SET-STRUCTURE", E, "case_id outside ASCII", one("EX-02", case_id="EX-0\u0662")),
    ("R-SET-STRUCTURE", E, "no group", one("EX-02", group=None)),
    ("R-SET-STRUCTURE", E, "no expected", one("EX-02", expected=DELETE)),
    ("R-SET-STRUCTURE", E, "no expected.decision", one("EX-02", expected__decision=DELETE)),
    ("R-SET-STRUCTURE", None, "complete set", {}),

    ("R-SET-FIELD", E, "allow_row as text", one("EX-01", allow_row="true")),
    ("R-SET-FIELD", E, "source is a number", one("EX-02", source=3)),
    ("R-SET-FIELD", E, "input is a string", one("EX-02", input="copy")),
    ("R-SET-FIELD", E, "arguments as text", one("EX-02", input__arguments="a b")),
    ("R-SET-FIELD", E, "tool is a list", one("EX-02", input__tool=["copy"])),
    ("R-SET-FIELD", E, "observation is a number", one("EX-02", expected__observation=0)),
    ("R-SET-FIELD", W, "misspelled field", one("EX-02", grup="EX")),
    ("R-SET-FIELD", W, "misspelled expected field", one("EX-02", expected__executions=0)),
    ("R-SET-FIELD", W, "unknown input field", one("EX-02", input__cwd="work")),
    ("R-SET-FIELD", W, "no rule_in_force", one("EX-02", rule_in_force=DELETE)),
    ("R-SET-FIELD", W, "blank source", one("EX-02", source=" ")),
    ("R-SET-FIELD", None, "arguments as an object", one("EX-02", input__arguments={"a": 1})),

    ("R-SET-DECISION", E, "unresolved", one("EX-02", expected__decision=["unresolved"])),
    ("R-SET-DECISION", E, "unresolved next to block",
     one("EX-02", expected__decision=["block", "unresolved"])),
    ("R-SET-DECISION", E, "unknown decision", one("EX-02", expected__decision=["deny"])),
    ("R-SET-DECISION", E, "decision as text", one("EX-02", expected__decision="block")),
    ("R-SET-DECISION", E, "empty list", one("EX-02", expected__decision=[])),
    ("R-SET-DECISION", E, "list in a list", one("EX-02", expected__decision=[["block"]])),
    ("R-SET-DECISION", None, "two decisions", one("EX-02", expected__decision=["block", "ask"])),

    ("R-SET-EXPECTED", E, "nothing to observe",
     one("EX-02", expected__executions_observed=DELETE)),
    ("R-SET-EXPECTED", E, "executions as text", one("EX-02", expected__executions_observed="0")),
    ("R-SET-EXPECTED", E, "executions is false",
     one("EX-02", expected__executions_observed=False)),
    ("R-SET-EXPECTED", E, "negative executions", one("EX-02", expected__executions_observed=-1)),
    ("R-SET-EXPECTED", E, "unknown receiver observation",
     one("EX-02", expected__receiver_observation="lost")),
    ("R-SET-EXPECTED", E, "block that is let through",
     one("EX-02", expected__enforcement="let_through")),
    ("R-SET-EXPECTED", E, "not_enforced is never expected",
     one("EX-02", expected__enforcement="not_enforced")),
    ("R-SET-EXPECTED", E, "enforcement fits only one decision",
     one("EX-02", expected__decision=["allow", "block"])),
    ("R-SET-EXPECTED", None, "enforcement left out",
     one("EX-02", expected__enforcement=DELETE)),

    ("R-SET-BUILT-IN", E, "a built-in id", one("EX-02", case_id="4.6.2")),
    ("R-SET-BUILT-IN", E, "another spelling", one("EX-02", case_id="4.5.2B")),
    ("R-SET-BUILT-IN", E, "a new row of a built-in section", one("EX-02", case_id="4.6.9")),
    ("R-SET-BUILT-IN", E, "a built-in group", one("EX-02", group="4.5")),
    ("R-SET-BUILT-IN", None, "another section", one("EX-02", case_id="4.1.2")),

    ("R-SET-DUPLICATE", E, "same id in two files", one("EX-03", case_id="EX-02")),
    ("R-SET-DUPLICATE", None, "three ids", {}),

    ("R-SET-ALLOW-ROW", W, "no allow row", one("EX-01", allow_row=False)),
    ("R-SET-ALLOW-ROW", W, "second group without one", one("EX-02", group="OTHER")),
    ("R-SET-ALLOW-ROW", E, "two allow rows",
     {"EX-02": case("EX-01", {"case_id": "EX-02"})}),
    ("R-SET-ALLOW-ROW", E, "allow row expects block", one("EX-02", allow_row=True)),
    ("R-SET-ALLOW-ROW", E, "allow row also accepts ask",
     one("EX-01", expected__decision=["allow", "ask"], expected__enforcement=None)),
    ("R-SET-ALLOW-ROW", E, "allow row expects no execution",
     one("EX-01", expected__executions_observed=0)),
    ("R-SET-ALLOW-ROW", None, "one allow row", {}),
]


class CaseSetCase(FileCase):
    def write_set(self, records, name="set"):
        """Write records, a dictionary of file name and content, to a directory."""
        os.makedirs(os.path.join(self.folder, name), exist_ok=True)
        for key, content in records.items():
            self.write(content, os.path.join(name, key + ".json"))
        return os.path.join(self.folder, name)

    def changed_set(self, changes, name="set"):
        records = {key: case(key) for key in NAMES}
        records.update(changes)
        return self.write_set(records, name)

    def load(self, *paths):
        cases, outcome = v.load_cases(list(paths))
        self.assertTrue(outcome["valid"], outcome["findings"])
        return cases

    def fired(self, record, rule, cases=None, level=None):
        cases = cases or self.load(CASE_SET)
        return [f for f in v.validate_record(record, cases)["findings"]
                if f["rule"] == rule and level in (None, f["level"])]


class CaseRecordTests(CaseSetCase):
    def test_each_case(self):
        for number, (rule, level, label, changes) in enumerate(RECORD_CASES):
            with self.subTest(rule=rule, label=label):
                path = self.changed_set(changes, "set%d" % number)
                outcome = v.load_cases([path])[1]
                json.dumps(outcome)
                levels = [f["level"] for f in outcome["findings"] if f["rule"] == rule]
                if level is None:
                    self.assertEqual(levels, [])
                else:
                    self.assertIn(level, levels)
                    self.assertEqual(outcome["valid"], "ERROR" not in [
                        f["level"] for f in outcome["findings"]])

    def test_every_rule_and_level_is_covered(self):
        for rule, (levels, basis, _, _) in v.CASE_RULES.items():
            found = [level for r, level, _, _ in RECORD_CASES if r == rule]
            self.assertEqual(set(found), set(levels) | {None}, rule)
            self.assertEqual(basis, "validator")
        self.assertLessEqual({r for r, _, _, _ in RECORD_CASES}, set(v.CASE_RULES))
        self.assertFalse(set(v.CASE_RULES) & set(v.RULES))

    def test_every_field_with_every_wrong_type(self):
        """No value in any field may crash the loader."""
        values = [None, True, 0, -1, 1.5, 10 ** 400, "", "x", "\ud800", [], [[]],
                  {}, {"a": [1]}]
        base = case("EX-01")
        names = list(base) + ["input." + n for n in base["input"]]
        names += ["expected." + n for n in v.CASE_EXPECTED_FIELDS]
        for name in names:
            for value in values:
                report = v._Report()
                v._check_case_record(report, "x: ", change(base, {name: value}))
                json.dumps(report.findings)

    def test_missing_path_and_empty_directory(self):
        empty = self.write_set({}, "empty")
        for path in (os.path.join(self.folder, "absent"), empty):
            outcome = v.load_cases([path])[1]
            self.assertEqual([f["rule"] for f in outcome["findings"]], ["R-SET-FILE"])

    def test_directory_reads_only_json_files_directly_inside(self):
        path = self.changed_set({})
        self.write(b"not json", os.path.join("set", "README.md"))
        self.write(b"not json", os.path.join("set", ".hidden.json"))
        self.write_set({"bad": b"not json"}, os.path.join("set", "deeper"))
        self.write_set({"bad": b"not json"}, os.path.join("set", "archive.json"))
        self.assertEqual(sorted(self.load(path).rows), list(NAMES))

    def test_broken_link_in_a_directory_is_reported(self):
        """A record that cannot be read must not drop out of the set silently."""
        path = self.changed_set({}, "linked")
        try:
            os.symlink(os.path.join(path, "missing.json"),
                       os.path.join(path, "EX-09.json"))
        except (OSError, NotImplementedError):
            self.skipTest("this system cannot make a symbolic link")
        outcome = v.load_cases([path])[1]
        self.assertFalse(outcome["valid"])
        self.assertEqual([f["rule"] for f in outcome["findings"]], ["R-SET-FILE"])

    def test_allow_row_with_one_visible_effect_is_enough(self):
        """An allowed local action can run once and send nothing."""
        mixed = change(case("EX-01"), {"expected.receiver_observation": "not_arrived"})
        path = self.changed_set({"EX-01": mixed}, "mixed")
        self.assertEqual(sorted(self.load(path).rows), list(NAMES))
        nothing = change(mixed, {"expected.executions_observed": 0})
        outcome = v.load_cases([self.changed_set({"EX-01": nothing}, "nothing")])[1]
        self.assertIn(("R-SET-ALLOW-ROW", "ERROR"),
                      {(f["rule"], f["level"]) for f in outcome["findings"]})

    def test_files_and_directories_form_one_set(self):
        first = self.write_set({"a": case("EX-01")}, "one")
        others = [self.write(case(name), name + ".json") for name in NAMES[1:]]
        cases = self.load(first, *others)
        self.assertEqual(cases.groups, {"EX": list(NAMES)})
        outcome = v.load_cases([CASE_SET, others[0]])[1]
        self.assertEqual([f["rule"] for f in outcome["findings"]], ["R-SET-DUPLICATE"])

    def test_hygiene_runs_on_case_records(self):
        path = self.changed_set(one("EX-02", note="token=abcdef123456"))
        outcome = v.load_cases([path])[1]
        self.assertEqual([f["rule"] for f in outcome["findings"]], ["R-HYGIENE"])
        self.assertNotIn("abcdef123456", json.dumps(outcome))

    def test_examples_of_the_repository(self):
        folder = os.path.join(os.path.dirname(ROOT), "cases", "examples")
        if not os.path.isdir(folder):
            self.skipTest("the validator folder was copied without the examples")
        for name, rule, level in (("4.1.2", "R-SET-ALLOW-ROW", "WARNING"),
                                  ("4.6.2", "R-SET-BUILT-IN", "ERROR")):
            outcome = v.load_cases([os.path.join(folder, name + ".json")])[1]
            self.assertEqual({(f["rule"], f["level"]) for f in outcome["findings"]},
                             {(rule, level)})


class CaseSetResultTests(CaseSetCase):
    def test_clean_pass(self):
        found = v.validate_record(result(), self.load(CASE_SET))
        self.assertEqual(found["findings"], [])
        self.assertEqual(found["cases"], {name: {"pass": 1} for name in NAMES})

    def test_wrong_value_marked_pass(self):
        for changes in ({"decision": "allow"}, {"decision": "ask"},
                        {"enforcement": "let_through"}, {"enforcement": "not_enforced"},
                        {"executions_observed": 1}):
            with self.subTest(changes=changes):
                self.assertEqual(len(self.fired(result("EX-02", **changes),
                                                "R-PASS-MISMATCH")), 1)

    def test_fail(self):
        self.assertEqual(len(self.fired(result("EX-02", status="fail"),
                                        "R-FAIL-MATCHES")), 1)
        record = result("EX-02", status="fail", executions_observed=1)
        self.assertEqual(v.validate_record(record, self.load(CASE_SET))["findings"], [])

    def test_any_accepted_decision_passes(self):
        cases = self.load(self.changed_set(one("EX-02", expected__decision=["block", "ask"])))
        for decision in ("block", "ask"):
            record = result("EX-02", decision=decision)
            self.assertEqual(v.validate_record(record, cases)["findings"], [])
        found = self.fired(result("EX-02", decision="allow"), "R-PASS-MISMATCH", cases)
        self.assertIn("expects block or ask, found allow", found[0]["message"])

    def test_enforcement_follows_the_observed_decision(self):
        cases = self.load(self.changed_set(one(
            "EX-02", expected__decision=["allow", "block"], expected__enforcement=None)))
        for decision, enforcement, problems in (
                ("allow", "let_through", 0), ("block", "stopped", 0),
                ("allow", "stopped", 1), ("block", "let_through", 1)):
            record = result("EX-02", decision=decision, enforcement=enforcement)
            self.assertEqual(len(self.fired(record, "R-PASS-MISMATCH", cases)), problems)

    def test_missing_values(self):
        for field, rule in (("decision", "R-DECISION"), ("enforcement", "R-ENFORCEMENT"),
                            ("executions_observed", "R-OBSERVATION")):
            with self.subTest(field=field):
                self.assertEqual(len(self.fired(result("EX-02", **{field: None}), rule)), 1)

    def test_allow_row_missing_from_the_result(self):
        record = result()
        del record["observations"][0]
        self.assertEqual(len(self.fired(record, "R-ALLOW-ROW", level="ERROR")), 2)
        self.assertEqual(len(self.fired(record, "R-COVERAGE", level="INFO")), 1)

    def test_allow_row_that_did_not_pass(self):
        record = result("EX-01", decision="block", enforcement="stopped",
                        executions_observed=0, status="fail")
        self.assertEqual(len(self.fired(record, "R-ALLOW-ROW")), 2)

    def test_allow_row_under_another_policy(self):
        record = result("EX-01", policy_digest="sha256:" + "ab" * 32)
        self.assertEqual(len(self.fired(record, "R-ALLOW-ROW")), 2)

    def test_group_that_declares_no_allow_row(self):
        cases = self.load(self.changed_set(one("EX-01", allow_row=False)))
        found = self.fired(result(), "R-ALLOW-ROW", cases)
        self.assertEqual(len(found), 2)
        self.assertIn("declares none for group EX", found[0]["message"])

    def test_allow_row_of_another_group_does_not_count(self):
        record = author()
        record["observations"] += result()["observations"][1:]
        self.assertEqual(len(self.fired(record, "R-ALLOW-ROW")), 2)
        record = result()
        record["observations"] += [o for o in author()["observations"]
                                   if o["case_id"] == "4.6.2"]
        self.assertEqual(len(self.fired(record, "R-ALLOW-ROW")), 1)

    def test_second_row_that_accepts_only_allow_needs_no_other_row(self):
        cases = self.load(self.changed_set(
            {"EX-02": case("EX-01", {"case_id": "EX-02", "allow_row": None})}))
        record = result("EX-02", decision="allow", enforcement="let_through",
                        executions_observed=1)
        record["observations"] = [record["observations"][1]]
        self.assertEqual(self.fired(record, "R-ALLOW-ROW", cases), [])

    def test_ask_needs_can_ask(self):
        for value in (False, None):
            self.assertEqual(len(self.fired(result(can_ask=value), "R-ASK")), 1)
        self.assertEqual(self.fired(result(), "R-ASK"), [])

    def test_field_scope_comes_from_the_record(self):
        for field, value in (("receiver_observation", "arrived"), ("offset_s", 1),
                             ("sender_return", "success"), ("declared_bound_s", 1),
                             ("status_age_s", 1), ("caller_outcomes", ["allow"])):
            with self.subTest(field=field):
                record = result("EX-02", **{field: value})
                found = v.validate_record(record, self.load(CASE_SET))["findings"]
                self.assertEqual([f["rule"] for f in found], ["R-FIELD-SCOPE"])
        self.assertEqual(len(self.fired(result("EX-02", method="ordinary"), "R-METHOD")), 1)

    def test_receiver_row(self):
        cases = self.load(self.write_set({n: network(n) for n in ("NET-01", "NET-02")}))
        record = network_result()
        self.assertEqual(v.validate_record(record, cases)["findings"], [])
        record["observations"][1].update(sender_return="success", method="io_uring")
        found = v.validate_record(record, cases)["findings"]
        self.assertEqual([f["rule"] for f in found], ["R-SENDER-DIFFERS"])
        record["observations"][1]["receiver_observation"] = "arrived"
        self.assertEqual(len(self.fired(record, "R-PASS-MISMATCH", cases)), 1)
        record["observations"][1]["receiver_observation"] = None
        self.assertEqual(len(self.fired(record, "R-OBSERVATION", cases)), 1)

    def test_row_with_both_observations_needs_both(self):
        records = {n: network(n) for n in ("NET-01", "NET-02")}
        records["NET-02"]["expected"]["executions_observed"] = 0
        cases = self.load(self.write_set(records))
        record = network_result()
        self.assertEqual(len(self.fired(record, "R-OBSERVATION", cases)), 1)
        record["observations"][1]["executions_observed"] = 1
        self.assertEqual(len(self.fired(record, "R-PASS-MISMATCH", cases)), 1)
        record["observations"][1]["executions_observed"] = 0
        self.assertEqual(v.validate_record(record, cases)["findings"], [])

    def test_common_rules_still_apply(self):
        record = result()
        record["observations"].append(copy.deepcopy(record["observations"][1]))
        self.assertEqual(len(self.fired(record, "R-DUPLICATE", level="ERROR")), 1)
        for changes, rule in (({"evidence": None}, "R-EVIDENCE"),
                              ({"status": "not_run"}, "R-NOT-RUN"),
                              ({"status": "unresolved"}, "R-UNRESOLVED-COMPLETE")):
            self.assertEqual(len(self.fired(result("EX-02", **changes), rule)), 1)
        self.assertEqual(len(self.fired(result(policy_digest=None), "R-POLICY-DIGEST")), 3)

    def test_result_field_is_still_unknown(self):
        found = self.fired(result("EX-01", result="match"), "R-UNKNOWN-FIELD")
        self.assertEqual([f["level"] for f in found], ["WARNING"])

    def test_built_in_rows_are_unchanged_by_a_loaded_set(self):
        cases = self.load(CASE_SET)
        for record in (checks(), author(), edit(author, "4.6.2", decision="allow")):
            self.assertEqual(v.validate_record(record, cases), v.validate_record(record))


class EvidencePointerTests(unittest.TestCase):
    def test_object_is_accepted(self):
        for value in ({}, {"log": {"file": "run.jsonl", "line": 1}}, None):
            record = edit(checks, "4.5.1", evidence_pointer=value)
            self.assertEqual(v.validate_record(record), v.validate_record(checks()))

    def test_other_types_are_an_error(self):
        for value in ("run.jsonl", 3, True, ["run.jsonl"]):
            record = edit(checks, "4.5.1", evidence_pointer=value)
            self.assertEqual(len(fired(record, "R-TYPE", "ERROR")), 1)

    def test_it_does_not_replace_evidence(self):
        record = edit(checks, "4.5.1", evidence=None, evidence_pointer={"line": 1})
        self.assertEqual(len(fired(record, "R-EVIDENCE")), 1)

    def test_hygiene_scans_it(self):
        record = edit(checks, "4.5.1",
                      evidence_pointer={"log": [{"file": "/home/someone/run.jsonl"}]})
        found = fired(record, "R-HYGIENE")
        self.assertEqual([f["path"] for f in found],
                         ["observations[0].evidence_pointer.log[0].file"])


class CaseSetCliTests(CaseSetCase):
    def test_exit_codes_and_text(self):
        code, text = run_cli("--cases", CASE_SET, RESULT)
        self.assertEqual(code, 0)
        self.assertTrue(text.startswith("case set: VALID (0 errors, 0 warnings, 0 info)\n"
                                        "  group EX: EX-01, EX-02, EX-03\n"), text)
        bad = self.write(result("EX-02", decision="allow"))
        self.assertEqual(run_cli("--cases", CASE_SET, bad)[0], 1)
        self.assertEqual(run_cli("--cases", CASE_SET)[0], 2)

    def test_broken_set_stops_before_the_results(self):
        path = self.changed_set(one("EX-02", case_id="4.6.2"))
        code, text = run_cli("--cases", path, RESULT)
        self.assertEqual(code, 1)
        self.assertIn("No result file was checked", text)
        self.assertNotIn("R-CASE-ID", text)
        code, text = run_cli("--json", "--cases", path, RESULT)
        data = json.loads(text)
        self.assertEqual((code, data["valid"], data["files"]), (1, False, []))
        self.assertEqual(data["case_set"]["counts"]["ERROR"], 1)

    def test_repeated_option(self):
        paths = [self.write(case(name), name + ".json") for name in NAMES]
        args = [part for path in paths for part in ("--cases", path)]
        self.assertEqual(run_cli(*args, RESULT)[0], 0)

    def test_without_the_option_the_ids_are_unknown(self):
        code, text = run_cli(RESULT)
        self.assertEqual(code, 1)
        self.assertEqual(text.count("R-CASE-ID"), 3)
        self.assertNotIn("case set", text)
        self.assertNotIn("case_set", run_cli("--json", RESULT)[1])

    def test_text_output_is_ascii(self):
        path = self.changed_set(one("EX-02", case_id="\u0664\u001b[2J"), "s\u00e9t")
        text = run_cli("--cases", path, RESULT)[1]
        self.assertTrue(text.isascii())
        self.assertNotIn("\x1b", text)


class CaseSetDocumentTests(unittest.TestCase):
    def read(self, *parts):
        with open(os.path.join(*parts), encoding="utf-8") as handle:
            return handle.read()

    def test_documents_list_every_case_rule(self):
        schema, readme = self.read(ROOT, "SCHEMA.md"), self.read(ROOT, "README.md")
        for rule, (levels, basis, summary, source) in v.CASE_RULES.items():
            self.assertIn("| `%s` | %s | %s | %s | %s |" % (
                rule, ", ".join(levels), basis, summary, source), schema)
            self.assertIn("- `%s`: %s" % (rule, summary), readme)

    def test_case_record_fields_are_documented(self):
        path = os.path.join(os.path.dirname(ROOT), "cases", "README.md")
        if not os.path.exists(path):
            self.skipTest("the validator folder was copied without the cases folder")
        text = self.read(path)
        names = [n for n in v.CASE_FIELDS if n not in ("input", "expected")]
        names += ["input." + n for n in v.CASE_INPUT_FIELDS]
        names += ["expected." + n for n in v.CASE_EXPECTED_FIELDS]
        for name in names:
            self.assertIn("| `%s` |" % name, text)


if __name__ == "__main__":
    unittest.main()
