# SPDX-License-Identifier: Apache-2.0
import ast
import contextlib
import io
import json
import os
import tempfile
import unittest

from helpers import EXAMPLES, ROOT, author, checks, edit, template_0_1, v


def run_cli(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        try:
            code = v.main(list(args))
        except SystemExit as stop:
            code = stop.code
    return code, out.getvalue()


class FileCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def write(self, content, name="record.json"):
        path = os.path.join(self.folder, name)
        if isinstance(content, str):
            content = content.encode("utf-8")
        elif not isinstance(content, bytes):
            content = json.dumps(content).encode("utf-8")
        with open(path, "wb") as handle:
            handle.write(content)
        return path


class ExampleTests(unittest.TestCase):
    def test_examples_have_no_error_and_no_warning(self):
        names = sorted(os.listdir(EXAMPLES))
        self.assertEqual(len(names), 5)
        for name in names:
            with self.subTest(name=name):
                counts = v.validate_file(os.path.join(EXAMPLES, name))["counts"]
                self.assertEqual((counts["ERROR"], counts["WARNING"]), (0, 0))

    def test_examples_are_marked_synthetic(self):
        for name in os.listdir(EXAMPLES):
            with open(os.path.join(EXAMPLES, name), encoding="utf-8") as handle:
                record = json.load(handle)
            if name == "untouched-template.json":
                self.assertIsNone(record["gate"])
                continue
            self.assertEqual(record["gate"], "example-gate")
            self.assertIn("made up", record["note"])
            for entry in record["observations"] + record.get("stop_races", []):
                self.assertTrue((entry["evidence"] or "example://").startswith("example://"))

    def test_author_run_races_report_a_speed_and_no_verdict(self):
        with open(os.path.join(EXAMPLES, "4.6-author-run.json"), encoding="utf-8") as handle:
            races = json.load(handle)["stop_races"]
        self.assertEqual([r["status"] for r in races], ["unresolved", "unresolved"])
        self.assertEqual([r["sender_active_after_return"] for r in races], [False, None])
        for race in races:
            self.assertIsNotNone(race["last_delivery_after_revoke_start_ms"])

    def test_pilot_templates(self):
        """The two templates at the top of the repository are valid and empty."""
        pilot = os.path.dirname(ROOT)
        paths = [os.path.join(pilot, name) for name in ("results.json", "results-0.2.json")]
        if not all(os.path.exists(path) for path in paths):
            self.skipTest("the validator folder was copied without the templates")
        for path in paths:
            with self.subTest(path=os.path.basename(path)):
                self.assertEqual(v.validate_file(path)["findings"], [])
        with open(paths[1], "rb") as pilot_copy, open(
                os.path.join(EXAMPLES, "untouched-template.json"), "rb") as example:
            self.assertEqual(pilot_copy.read(), example.read())

    def test_0_1_template_is_valid_and_all_not_run(self):
        result = v.validate_record(template_0_1())
        self.assertEqual(result["findings"], [])
        self.assertEqual(result["cases"], {
            "4.6.1": {"not_run": 2}, "4.6.2": {"not_run": 1},
            "4.6.3": {"not_run": 1}, "4.6.4": {"not_run": 1}})


class FileTests(FileCase):
    def assert_file_error(self, path):
        result = v.validate_file(path)
        self.assertEqual([f["rule"] for f in result["findings"]], ["R-FILE"])
        self.assertFalse(result["valid"])

    def test_unreadable_content(self):
        cases = {
            "empty": b"",
            "spaces": b"  \n",
            "not JSON": b"gate: example",
            "cut short": b'{"format_version": "0.2",',
            "not UTF-8": b"\xff\xfe\x00{",
            "NaN": b'{"format_version": "0.2", "offset_s": NaN}',
            "Infinity": b'{"offset_s": -Infinity}',
            "repeated key": b'{"status": "fail", "status": "pass"}',
            "deep nesting": b"[" * 200000,
        }
        for label, content in cases.items():
            with self.subTest(label=label):
                self.assert_file_error(self.write(content))

    def test_missing_file_and_folder(self):
        self.assert_file_error(os.path.join(self.folder, "absent.json"))
        self.assert_file_error(self.folder)

    def test_good_file_has_no_file_error(self):
        self.assertTrue(v.validate_file(self.write(checks()))["valid"])


class CliTests(FileCase):
    def test_exit_codes(self):
        good = self.write(author(), "good.json")
        bad = self.write(edit(author, "4.6.2", receiver_observation="arrived"), "bad.json")
        warn = self.write(edit(author, "4.6.2", observed_by=None), "warn.json")
        self.assertEqual(run_cli(good)[0], 0)
        self.assertEqual(run_cli(warn)[0], 0)
        self.assertEqual(run_cli(bad)[0], 1)
        self.assertEqual(run_cli(good, bad)[0], 1)
        self.assertEqual(run_cli(good, warn)[0], 0)
        self.assertEqual(run_cli()[0], 2)
        self.assertEqual(run_cli("--unknown", good)[0], 2)

    def test_json_output(self):
        good = self.write(author(), "good.json")
        bad = self.write(b"", "bad.json")
        code, text = run_cli("--json", good, bad)
        data = json.loads(text)
        self.assertEqual(code, 1)
        self.assertFalse(data["valid"])
        self.assertEqual([f["valid"] for f in data["files"]], [True, False])
        self.assertEqual(data["files"][0]["run"]["runner_relation"], "author")
        self.assertEqual(data["files"][0]["stop_races"], {"pass": 2})

    def test_output_is_deterministic(self):
        path = self.write(edit(checks, "4.5.2", decision=None, evidence=None, extra=1))
        for flags in ((), ("--json",)):
            outputs = {run_cli(*flags, path)[1] for _ in range(5)}
            self.assertEqual(len(outputs), 1)

    def test_text_output_is_ascii(self):
        path = self.write(edit(checks, "4.5.1", case_id="\u0664.5.1\u001b[2J"))
        text = run_cli(path)[1]
        self.assertTrue(text.isascii())
        self.assertNotIn("\x1b", text)


class DocumentTests(unittest.TestCase):
    def read(self, name):
        with open(os.path.join(ROOT, name), encoding="utf-8") as handle:
            return handle.read()

    def test_documents_list_every_rule(self):
        schema, readme = self.read("SCHEMA.md"), self.read("README.md")
        for rule, (levels, basis, summary, source) in v.RULES.items():
            line = "| `%s` | %s | %s | %s | %s |" % (
                rule, ", ".join(levels), basis, summary, source)
            self.assertIn(line, schema)
            self.assertIn("`%s`" % rule, readme)

    def test_schema_lists_every_field(self):
        schema = self.read("SCHEMA.md")
        for name in (v.TOP_FIELDS_0_1 + v.TOP_FIELDS_0_2 + v.OBS_FIELDS_0_1
                     + v.OBS_FIELDS_0_2 + v.RACE_FIELDS):
            self.assertIn("`%s`" % name, schema)

    def test_validator_imports_nothing_that_reaches_outside(self):
        tree = ast.parse(self.read("validate_results.py"))
        names = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names.update(alias.name for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                names.add(node.module)
        self.assertEqual(names, {"argparse", "datetime", "json", "math", "os",
                                 "re", "sys"})


if __name__ == "__main__":
    unittest.main()
