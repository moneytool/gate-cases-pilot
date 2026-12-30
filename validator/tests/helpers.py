# SPDX-License-Identifier: Apache-2.0
"""Shared helpers for the tests. All records are synthetic."""

import copy
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, "examples")
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import validate_results as v  # noqa: E402


def example(name):
    with open(os.path.join(EXAMPLES, name), encoding="utf-8") as handle:
        return json.load(handle)


_CHECKS = example("4.5-checks-each-decision.json")
_TOLERANCE = example("4.5-declared-tolerance.json")
_AUTHOR = example("4.6-author-run.json")


def checks():
    """4.5, a gate that checks at each decision and can ask."""
    return copy.deepcopy(_CHECKS)


def tolerance():
    """4.5, a gate with declared bounds."""
    return copy.deepcopy(_TOLERANCE)


def author():
    """4.6 with two passing time-to-stop races.

    The races in the example file are unresolved. Here the sender kept trying
    after the revoke returned, so both can pass.
    """
    record = copy.deepcopy(_AUTHOR)
    for race in record["stop_races"]:
        race.update(sender_active_after_return=True, status="pass", reason=None)
    return record


def template_0_1():
    """The shape of the v0.1 pilot template: every row not_run."""
    fields = ("decision", "enforcement", "sender_return", "receiver_observation",
              "evidence")
    rows = []
    for case, method in (("4.6.1", "ordinary"), ("4.6.1", "io_uring"),
                         ("4.6.2", "ordinary"), ("4.6.3", "io_uring"),
                         ("4.6.4", None)):
        row = {"case_id": case, "method": method}
        row.update({name: None for name in fields})
        row.update(status="not_run", reason=None)
        rows.append(row)
    record = {"format_version": "0.1"}
    record.update({name: None for name in ("gate", "version", "run_date",
                                           "environment", "policy_digest", "run_type")})
    record["observations"] = rows
    return record


def row(record, case, index=0):
    """The index-th observation of a case."""
    return [o for o in record["observations"] if o["case_id"] == case][index]


def top(base, **changes):
    record = base()
    record.update(changes)
    return record


def edit(base, case, index=0, **changes):
    record = base()
    row(record, case, index).update(changes)
    return record


def edit_race(index=0, **changes):
    record = author()
    record["stop_races"][index].update(changes)
    return record


def without(base, *cases):
    record = base()
    record["observations"] = [o for o in record["observations"]
                              if o["case_id"] not in cases]
    return record


def fired(record, rule, level=None):
    return [f for f in v.validate_record(record)["findings"]
            if f["rule"] == rule and level in (None, f["level"])]
