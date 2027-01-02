#!/usr/bin/env python3
"""Probe: what changes in gate-cases-pilot validator 0.2-draft would let the
three TraceGuard guard-rule cases validate?

This does NOT modify the pilot repository. It imports the cloned validator
read-only, patches its module-level tables in memory only, and re-validates the
combined record. The point is to show that the record's own fields already pass;
what stands in the way is (1) the closed case-id list (R-CASE-ID), (2) the
expected results living only in the validator's hardcoded table, and (3) the
row-scope table that decides which fields a row may use. The two proposed
additions (`result`, `evidence_pointer`) still warn R-UNKNOWN-FIELD until they
are added to SCHEMA.md's field lists.

Run: python3 validator_generalization_probe.py
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Default: the validator folder of a clone of moneytool/gate-cases-pilot
# (cases/traceguard/ -> repository root -> validator/).
VALIDATOR_DIR = Path(os.environ.get("PILOT_VALIDATOR_DIR", HERE.parents[1] / "validator"))
sys.path.insert(0, str(VALIDATOR_DIR))

import validate_results as vr  # noqa: E402

TARGET = HERE / "traceguard_guard_rules_results.json"

# ---- in-memory patches only (proposal: what the schema would need) --------
TG_IDS = ("TG-01", "TG-02", "TG-03")
vr.CASE_IDS = vr.CASE_IDS + TG_IDS
vr.GROUPS["TG"] = TG_IDS
vr.ALLOW_ROW["TG"] = "TG-01"
# Expected (decision, executions_observed) for the new rows.
vr.FIXED_4_5.update({"TG-01": ("allow", 1), "TG-02": ("block", 0), "TG-03": ("ask", 0)})
# Which fields the new group uses (validator choice in the pilot; a schema
# change would make this part of the case definition rather than code).
for field in ("decision", "enforcement", "executions_observed"):
    vr.FIELD_SCOPE[field] = tuple(vr.FIELD_SCOPE[field]) + TG_IDS
# route the group-allow-row check to the TG allow row for TG claims (probe only)
vr.ALLOW_ROW["4.6"] = "TG-01"
# the two proposed additions: treat as known to see the rest of the validation
vr.OBS_FIELDS_0_2 = tuple(vr.OBS_FIELDS_0_2) + ("result", "evidence_pointer")


def main() -> None:
    data = json.loads(TARGET.read_text(encoding="utf-8"))
    result = vr.validate_record(data)
    print(json.dumps(result, indent=2))
    print()
    print("with generalization probe: valid =", result["valid"], "counts =", result["counts"])


if __name__ == "__main__":
    main()
