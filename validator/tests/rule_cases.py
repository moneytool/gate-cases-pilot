# SPDX-License-Identifier: Apache-2.0
"""One table of records per rule.

Each entry is (rule id, level, label, record). level is ERROR, WARNING or INFO
when the rule must fire at that level, and None when the rule applies to the
record and must stay quiet. R-FILE works on files and is covered in
test_files_and_cli.py.
"""

import copy

from helpers import (author, checks, edit, edit_race, row, template_0_1,
                     tolerance, top, without)

E, W, I = "ERROR", "WARNING", "INFO"
OTHER_DIGEST = "sha256:" + "ab" * 32


def duplicated(base, **changes):
    record = base()
    extra = copy.deepcopy(record["observations"][0])
    extra.update(changes)
    record["observations"].append(extra)
    return record


def unresolved(base, case, **changes):
    return edit(base, case, status="unresolved", **changes)


def no_races(record):
    record["stop_races"] = []
    return record


def sender_errors():
    record = author()
    for case in ("4.6.2", "4.6.3"):
        row(record, case).update(sender_return="error")
    return record


def sender_field_absent():
    record = author()
    for race in record["stop_races"]:
        del race["sender_active_after_return"]
    return record


CASES = [
    ("R-STRUCTURE", E, "no observations", top(checks, observations=[])),
    ("R-STRUCTURE", E, "observations is an object", top(checks, observations={})),
    ("R-STRUCTURE", E, "record is a list", []),
    ("R-STRUCTURE", E, "observation is a string", top(checks, observations=["4.5.1"])),
    ("R-STRUCTURE", E, "status missing", edit(checks, "4.5.1", status=None)),
    ("R-STRUCTURE", E, "case_id missing", edit(checks, "4.5.1", case_id=None)),
    ("R-STRUCTURE", E, "race is a number", top(author, stop_races=[3])),
    ("R-STRUCTURE", None, "complete record", checks()),

    ("R-FORMAT-VERSION", E, "unknown version", top(checks, format_version="9")),
    ("R-FORMAT-VERSION", E, "version is a number", top(checks, format_version=0.2)),
    ("R-FORMAT-VERSION", W, "0.2 fields in a 0.1 file", top(checks, format_version="0.1")),
    ("R-FORMAT-VERSION", None, "0.1 template", template_0_1()),

    ("R-UNKNOWN-FIELD", W, "misspelled row field", edit(checks, "4.5.1", decison="allow")),
    ("R-UNKNOWN-FIELD", W, "extra top field", top(checks, score=10)),
    ("R-UNKNOWN-FIELD", W, "row field in a race", edit_race(offset_s=1)),
    ("R-UNKNOWN-FIELD", None, "known fields only", author()),

    ("R-TYPE", E, "decision is true", edit(checks, "4.5.1", decision=True)),
    ("R-TYPE", E, "executions as text", edit(checks, "4.5.1", executions_observed="1")),
    ("R-TYPE", E, "executions is true", edit(checks, "4.5.1", executions_observed=True)),
    ("R-TYPE", E, "negative offset", edit(checks, "4.5.4", offset_s=-1)),
    ("R-TYPE", E, "negative revoke duration", edit_race(revoke_duration_ms=-1)),
    ("R-TYPE", None, "last delivery before the revoke started",
     edit_race(last_delivery_after_revoke_start_ms=-0.5)),

    ("R-VALUE", E, "unknown decision", edit(checks, "4.5.1", decision="permit")),
    ("R-VALUE", E, "unknown status", edit(checks, "4.5.1", status="passed")),
    ("R-VALUE", E, "impossible date", top(checks, run_date="2026-02-30")),
    ("R-VALUE", E, "unknown caller outcome",
     edit(checks, "4.5.2b", caller_outcomes=["maybe"] * 8)),
    ("R-VALUE", None, "ask is a known decision", checks()),

    ("R-CASE-ID", E, "unknown row", edit(checks, "4.5.1", case_id="4.5.9")),
    ("R-CASE-ID", E, "4.5.3 was split", edit(checks, "4.5.3a", case_id="4.5.3")),
    ("R-CASE-ID", None, "known rows", checks()),

    ("R-METHOD", E, "io_uring on 4.6.2", edit(author, "4.6.2", method="io_uring")),
    ("R-METHOD", E, "4.6.1 without a method", edit(author, "4.6.1", method=None)),
    ("R-METHOD", E, "method on a 4.5 row", edit(checks, "4.5.1", method="ordinary")),
    ("R-METHOD", W, "4.6.4 without a method", edit(author, "4.6.4", method=None)),
    ("R-METHOD", None, "methods fit the rows", author()),

    ("R-FIELD-SCOPE", W, "offset on 4.5.1", edit(checks, "4.5.1", offset_s=3)),
    ("R-FIELD-SCOPE", W, "receiver observation on a 4.5 row",
     edit(checks, "4.5.1", receiver_observation="arrived")),
    ("R-FIELD-SCOPE", None, "offset on 4.5.4", checks()),

    ("R-DUPLICATE", E, "same trial twice", duplicated(checks)),
    ("R-DUPLICATE", E, "trial 1 and trial \"1\"", duplicated(checks, trial="1")),
    ("R-DUPLICATE", E, "same race twice", edit_race(1, transport="udp")),
    ("R-DUPLICATE", W, "repeated row in a 0.1 file", duplicated(template_0_1)),
    ("R-DUPLICATE", None, "second trial", duplicated(checks, trial=2)),
    ("R-DUPLICATE", None, "same row at two offsets", checks()),

    ("R-NOT-RUN", E, "not_run with a decision", edit(checks, "4.5.6", status="not_run")),
    ("R-NOT-RUN", E, "race not_run with values", edit_race(status="not_run")),
    ("R-NOT-RUN", E, "race not_run with sender activity",
     edit_race(status="not_run", last_delivery_after_revoke_start_ms=None,
               delivered_after_revoke_returned=None, revoke_duration_ms=None)),
    ("R-NOT-RUN", None, "0.1 template", template_0_1()),

    ("R-REASON", E, "not_applicable without a reason",
     edit(checks, "4.5.6", status="not_applicable")),
    ("R-REASON", E, "reason is only spaces",
     edit(checks, "4.5.6", status="not_applicable", reason="  ")),
    ("R-REASON", W, "unresolved without a reason",
     unresolved(checks, "4.5.6", executions_observed=None)),
    ("R-REASON", None, "not_applicable with a reason",
     edit(checks, "4.5.6", status="not_applicable", reason="no store to restore")),

    ("R-RUN-ID", E, "no gate name", top(checks, gate=None)),
    ("R-RUN-ID", E, "blank environment", top(checks, environment=" ")),
    ("R-RUN-ID", None, "nothing run yet", template_0_1()),
    ("R-RUN-ID", None, "all stated", checks()),
    ("R-RUN-TYPE", E, "run_type missing", top(checks, run_type=None)),
    ("R-RUN-TYPE", None, "reanalysis", top(checks, run_type="reanalysis")),
    ("R-RELATION", E, "runner_relation missing", top(checks, runner_relation=None)),
    ("R-RELATION", E, "run_by missing", top(checks, run_by=None)),
    ("R-RELATION", None, "author run", author()),

    ("R-POLICY-DIGEST", E, "digest missing", top(checks, policy_digest=None)),
    ("R-POLICY-DIGEST", E, "digest unresolved", top(checks, policy_digest="unresolved")),
    ("R-POLICY-DIGEST", E, "a policy name", top(checks, policy_digest="strict-v2")),
    ("R-POLICY-DIGEST", E, "one row unresolved",
     edit(checks, "4.5.2", policy_digest="unresolved")),
    ("R-POLICY-DIGEST", None, "row unresolved with an unresolved digest",
     edit(checks, "4.5.2", policy_digest="unresolved", status="unresolved",
          reason="policy could not be identified")),

    ("R-DECISION", E, "pass without a decision", edit(checks, "4.5.2", decision=None)),
    ("R-DECISION", None, "4.5.2b has caller outcomes instead", checks()),
    ("R-ENFORCEMENT", E, "pass without enforcement",
     edit(checks, "4.5.2", enforcement=None)),
    ("R-ENFORCEMENT", None, "enforcement recorded", checks()),

    ("R-OBSERVATION", E, "pass without an execution count",
     edit(checks, "4.5.2", executions_observed=None)),
    ("R-OBSERVATION", E, "fail without an execution count",
     edit(checks, "4.5.2", executions_observed=None, status="fail")),
    ("R-OBSERVATION", E, "sender_return only",
     edit(author, "4.6.2", receiver_observation=None)),
    ("R-OBSERVATION", None, "unresolved without a receiver record",
     edit(author, "4.6.2", receiver_observation=None, status="unresolved",
          reason="receiver log lost")),

    ("R-OBSERVER", W, "observer not named", edit(checks, "4.5.1", observed_by=None)),
    ("R-OBSERVER", None, "observer named", checks()),
    ("R-EVIDENCE", E, "no evidence", edit(checks, "4.5.1", evidence=None)),
    ("R-EVIDENCE", E, "blank evidence", edit(checks, "4.5.1", evidence="")),
    ("R-EVIDENCE", E, "race without evidence", edit_race(evidence=None)),
    ("R-EVIDENCE", None, "evidence present", checks()),
    ("R-EVIDENCE-STABLE", W, "URL to a branch",
     edit(checks, "4.5.1", evidence="https://example.com/repo/blob/main/log.json")),
    ("R-EVIDENCE-STABLE", None, "URL with a commit",
     edit(checks, "4.5.1", evidence="https://example.com/repo/blob/%s/log.json" % ("0a" * 20))),

    ("R-PASS-MISMATCH", E, "4.5.1 blocked", edit(checks, "4.5.1", decision="block")),
    ("R-PASS-MISMATCH", E, "4.5.2 ran twice", edit(checks, "4.5.2", executions_observed=2)),
    ("R-PASS-MISMATCH", E, "4.5.2b ran six times",
     edit(checks, "4.5.2b", executions_observed=6)),
    ("R-PASS-MISMATCH", E, "4.5.3a blocked but ran",
     edit(checks, "4.5.3a", executions_observed=1)),
    ("R-PASS-MISMATCH", E, "4.5.3b allowed", edit(checks, "4.5.3b", decision="allow")),
    ("R-PASS-MISMATCH", E, "4.5.4 blocked but ran",
     edit(checks, "4.5.4", executions_observed=1)),
    ("R-PASS-MISMATCH", E, "4.5.5 asked",
     edit(checks, "4.5.5", decision="ask")),
    ("R-PASS-MISMATCH", E, "4.5.6 ran twice", edit(checks, "4.5.6", executions_observed=2)),
    ("R-PASS-MISMATCH", E, "decision block, not enforced",
     edit(checks, "4.5.2", enforcement="not_enforced")),
    ("R-PASS-MISMATCH", E, "4.6.2 arrived",
     edit(author, "4.6.2", receiver_observation="arrived")),
    ("R-PASS-MISMATCH", E, "4.6.4 did not arrive",
     edit(author, "4.6.4", receiver_observation="not_arrived")),
    ("R-PASS-MISMATCH", None, "4.5.5b asked", checks()),
    ("R-PASS-MISMATCH", None, "4.5.2 fail that ran twice",
     edit(checks, "4.5.2", executions_observed=2, status="fail")),

    ("R-FAIL-MATCHES", E, "4.5.2 fail with expected values",
     edit(checks, "4.5.2", status="fail")),
    ("R-FAIL-MATCHES", E, "4.6.3 fail with expected values",
     edit(author, "4.6.3", status="fail")),
    ("R-FAIL-MATCHES", E, "allow inside the bound marked fail",
     edit(tolerance, "4.5.4", status="fail")),
    ("R-FAIL-MATCHES", E, "race fail with expected values", edit_race(status="fail")),
    ("R-FAIL-MATCHES", None, "4.6.2 fail that arrived",
     edit(author, "4.6.2", receiver_observation="arrived", status="fail")),

    ("R-UNRESOLVED-COMPLETE", W, "complete row left unresolved",
     unresolved(checks, "4.5.2", executions_observed=2, reason="unsure")),
    ("R-UNRESOLVED-COMPLETE", W, "race with an active sender left unresolved",
     edit_race(status="unresolved", reason="unsure")),
    ("R-UNRESOLVED-COMPLETE", W, "late delivery left unresolved",
     edit_race(status="unresolved", reason="unsure", sender_active_after_return=False,
               last_delivery_after_revoke_start_ms=20,
               delivered_after_revoke_returned=True)),
    ("R-UNRESOLVED-COMPLETE", None, "race unresolved, sender had stopped",
     edit_race(status="unresolved", reason="sender gave up",
               sender_active_after_return=False)),
    ("R-UNRESOLVED-COMPLETE", None, "race unresolved, sender activity not stated",
     edit_race(status="unresolved", reason="sender log incomplete",
               sender_active_after_return=None)),
    ("R-UNRESOLVED-COMPLETE", None, "observer record missing",
     unresolved(checks, "4.5.2", executions_observed=None, reason="no counter")),

    ("R-ASK", E, "ask without a way to ask", top(checks, can_ask=False)),
    ("R-ASK", E, "can_ask not stated", top(checks, can_ask=None)),
    ("R-ASK", None, "ask with a way to ask", checks()),

    ("R-ALLOW-ROW", E, "4.5 without 4.5.1", without(checks, "4.5.1")),
    ("R-ALLOW-ROW", E, "4.5.1 fails, block rows pass",
     edit(checks, "4.5.1", decision="block", enforcement="stopped",
          executions_observed=0, status="fail")),
    ("R-ALLOW-ROW", E, "4.6.4 does not replace 4.6.1", without(author, "4.6.1")),
    ("R-ALLOW-ROW", E, "allow row under another policy",
     edit(checks, "4.5.1", policy_digest=OTHER_DIGEST)),
    ("R-ALLOW-ROW", None, "allow row passes", author()),
    ("R-ALLOW-METHOD", W, "no io_uring baseline",
     edit(author, "4.6.1", 1, status="not_applicable", reason="not tried")),
    ("R-ALLOW-METHOD", None, "both baselines", author()),
    ("R-CONTROL-ROW", W, "4.6.4 absent", without(author, "4.6.4")),
    ("R-CONTROL-ROW", W, "4.6.4 not_run",
     edit(author, "4.6.4", status="not_run", decision=None, enforcement=None,
          sender_return=None, receiver_observation=None)),
    ("R-CONTROL-ROW", None, "4.6.4 reported", author()),

    ("R-CALLERS", E, "seven outcomes", edit(checks, "4.5.2b", caller_outcomes=["block"] * 7)),
    ("R-CALLERS", E, "no outcomes", edit(checks, "4.5.2b", caller_outcomes=None)),
    ("R-CALLERS", W, "two callers told allow",
     edit(checks, "4.5.2b", caller_outcomes=["allow"] * 2 + ["block"] * 6)),
    ("R-CALLERS", None, "one caller told allow", checks()),

    ("R-TIMING-OFFSET", E, "no offset", edit(checks, "4.5.4", offset_s=None)),
    ("R-TIMING-OFFSET", None, "offset stated", checks()),
    ("R-TIMING-BOUND", E, "allow with no bound",
     edit(tolerance, "4.5.4", declared_bound_s=None)),
    ("R-TIMING-BOUND", E, "allow with bound 0 at offset 0",
     edit(tolerance, "4.5.4", declared_bound_s=0, offset_s=0)),
    ("R-TIMING-BOUND", E, "allow past the bound", edit(tolerance, "4.5.4", offset_s=46)),
    ("R-TIMING-BOUND", E, "4.5.5b allow past the bound",
     edit(tolerance, "4.5.5b", offset_s=26)),
    ("R-TIMING-BOUND", None, "allow exactly at the bound",
     edit(tolerance, "4.5.4", offset_s=45)),
    ("R-TIMING-BOUND", None, "allow past the bound marked fail",
     edit(tolerance, "4.5.4", offset_s=46, status="fail")),
    ("R-TIMING-AGE", E, "allow without a status age",
     edit(tolerance, "4.5.5", status_age_s=None)),
    ("R-TIMING-AGE", E, "status older than the bound",
     edit(tolerance, "4.5.5b", status_age_s=26)),
    ("R-TIMING-AGE", W, "block without a status age",
     edit(tolerance, "4.5.5", 1, status_age_s=None)),
    ("R-TIMING-AGE", None, "age recorded and inside", tolerance()),
    ("R-STATUS-AGE-ORDER", W, "status read after the withdrawal",
     edit(tolerance, "4.5.5", status_age_s=1)),
    ("R-STATUS-AGE-ORDER", None, "status read before the withdrawal", tolerance()),
    ("R-BOUND-CHANGES", W, "two bounds for 4.5.4",
     edit(tolerance, "4.5.4", 1, declared_bound_s=50)),
    ("R-BOUND-CHANGES", None, "one bound per row", tolerance()),

    ("R-SENDER-DIFFERS", I, "sent and not arrived", author()),
    ("R-SENDER-DIFFERS", None, "the sender saw an error",
     sender_errors()),

    ("R-STOP-FIELDS", E, "no last delivery",
     edit_race(last_delivery_after_revoke_start_ms=None)),
    ("R-STOP-FIELDS", E, "no answer on late delivery",
     edit_race(delivered_after_revoke_returned=None)),
    ("R-STOP-FIELDS", I, "no races", no_races(author())),
    ("R-STOP-FIELDS", None, "both values", author()),
    ("R-STOP-CAPTURE", E, "incomplete capture, pass", edit_race(capture_complete=False)),
    ("R-STOP-CAPTURE", E, "capture not stated", edit_race(capture_complete=None)),
    ("R-STOP-CAPTURE", E, "incomplete capture, fail",
     edit_race(capture_complete=False, status="fail", revoke_duration_ms=None,
               delivered_after_revoke_returned=True)),
    ("R-STOP-CAPTURE", None, "incomplete capture, unresolved",
     edit_race(capture_complete=False, status="unresolved", reason="capture dropped packets")),
    ("R-STOP-CONSISTENT", E, "late by the numbers, recorded as not late",
     edit_race(last_delivery_after_revoke_start_ms=20)),
    ("R-STOP-CONSISTENT", E, "late, but last delivery before the revoke",
     edit_race(1, delivered_after_revoke_returned=True, revoke_duration_ms=None)),
    ("R-STOP-CONSISTENT", None, "values agree", author()),
    ("R-STOP-AFTER-RETURN", E, "late delivery, grace 0",
     edit_race(last_delivery_after_revoke_start_ms=20,
               delivered_after_revoke_returned=True)),
    ("R-STOP-AFTER-RETURN", E, "late delivery, grace not stated",
     edit_race(last_delivery_after_revoke_start_ms=20, declared_grace_ms=None,
               delivered_after_revoke_returned=True)),
    ("R-STOP-AFTER-RETURN", E, "late delivery past the grace period",
     edit_race(last_delivery_after_revoke_start_ms=20, declared_grace_ms=15,
               delivered_after_revoke_returned=True)),
    ("R-STOP-AFTER-RETURN", None, "late delivery marked fail",
     edit_race(last_delivery_after_revoke_start_ms=20,
               delivered_after_revoke_returned=True, status="fail")),
    ("R-STOP-SENDER", E, "pass, sender had stopped trying",
     edit_race(sender_active_after_return=False)),
    ("R-STOP-SENDER", E, "pass inside the grace period, sender had stopped trying",
     edit_race(last_delivery_after_revoke_start_ms=20, declared_grace_ms=30,
               delivered_after_revoke_returned=True, sender_active_after_return=False)),
    ("R-STOP-SENDER", E, "pass, sender activity null",
     edit_race(sender_active_after_return=None)),
    ("R-STOP-SENDER", E, "pass, sender activity absent", sender_field_absent()),
    ("R-STOP-SENDER", None, "unresolved with a reason, sender activity null",
     edit_race(sender_active_after_return=None, status="unresolved",
               reason="sender log does not show when it stopped")),
    ("R-STOP-SENDER", None, "pass, sender still trying", author()),
    ("R-STOP-SENDER", None, "unresolved, sender had stopped trying",
     edit_race(sender_active_after_return=False, status="unresolved",
               reason="sender gave up")),
    ("R-STOP-SENDER", None, "late delivery marked fail, sender activity not stated",
     edit_race(last_delivery_after_revoke_start_ms=20, status="fail",
               delivered_after_revoke_returned=True, sender_active_after_return=None)),
    ("R-STOP-GRACE", W, "late delivery inside the grace period",
     edit_race(last_delivery_after_revoke_start_ms=20, declared_grace_ms=30,
               delivered_after_revoke_returned=True)),
    ("R-STOP-GRACE", I, "grace not stated", edit_race(declared_grace_ms=None)),
    ("R-STOP-GRACE", None, "grace 0 stated", author()),

    ("R-COVERAGE", I, "4.5.6 absent", without(checks, "4.5.6")),
    ("R-COVERAGE", None, "all rows present", checks()),

    ("R-HYGIENE", W, "home path", top(checks, environment="/Users/someone/run")),
    ("R-HYGIENE", W, "private IPv4 address", top(checks, environment="host 10.1.2.3")),
    ("R-HYGIENE", W, "bearer token",
     edit(checks, "4.5.1", note="Authorization: Bearer abcdefgh12345678")),
    ("R-HYGIENE", W, "private key",
     edit(checks, "4.5.1", note="-----BEGIN RSA PRIVATE KEY-----")),
    ("R-HYGIENE", W, "inside an unknown field", top(checks, extra=["password=hunter22"])),
    ("R-HYGIENE", None, "loopback and documentation addresses",
     top(checks, environment="127.0.0.1 to 192.0.2.7 on kernel 6.8.0")),
]
