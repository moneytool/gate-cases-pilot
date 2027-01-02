# Validator for gate test case results

This is an independent working draft. No working-group endorsement or adoption is implied.

`validate_results.py` checks result files for two sections of the shared test cases for agent action gates: 4.5 (approval lifecycle) and 4.6 (access revoked while the connection stays open). It can also check results for other groups when you load their case records. It is one Python 3 file and uses only the standard library. It makes no network requests, starts no other programs and reads only the files you name.

## Run it

Run these from the `validator` folder.

```
python3 validate_results.py examples/4.6-author-run.json
python3 validate_results.py --json FILE [FILE...]
python3 validate_results.py --cases tests/case-set tests/case-set-result.json
python3 -m unittest discover -s tests -v
```

Exit code 0 means every file is valid. Exit code 1 means at least one file or the case set has an ERROR. Exit code 2 means the command line is wrong. Warnings do not change the exit code.

From Python, use `validate_file(path)` or `validate_record(data)`, where `data` is parsed JSON. To use case records, call `load_cases([path])`. It returns the case set and a result with the findings. Pass the case set as the second argument of `validate_file` or `validate_record`.

## Add a group without changing the validator

Write one [case record](../cases/README.md) per row, and load the records with `--cases PATH`.

- When `PATH` is a file, it holds one case record.
- When `PATH` is a directory, every `.json` file directly inside it is one case record. Subdirectories, hidden files and other files are not read. Keep result files somewhere else.
- `--cases` can be repeated. All records are then checked as one case set.

The case records give the accepted decisions, the expected observation and the allow row of each group. [SCHEMA.md](SCHEMA.md#case-sets) says how they are compared with a result. Rows of 4.5 and 4.6 keep their built-in expected results, and a case set cannot redefine them. Without `--cases` only those rows are known.

With `--cases` the output starts with the findings on the case set. With `--json` they are under `case_set`. When the case set has an ERROR, no result file is checked and the exit code is 1.

`tests/case-set/` is a small synthetic case set and `tests/case-set-result.json` is a result for it.

## Fill in a file

Copy [`results-0.2.json`](../results-0.2.json) from the top of this repository and fill in the rows you ran. Leave the rest as `not_run`. `examples/untouched-template.json` is the same file, kept here for the tests. The fields are in [SCHEMA.md](SCHEMA.md). The v0.1 template, [`results.json`](../results.json), is also accepted. To record a pass or fail, set `format_version` to 0.2 and add `run_by` and `runner_relation`.

The other files in `examples/` are synthetic. Their values are made up for the tests and no gate was run. In `4.6-author-run.json` both time-to-stop races are `unresolved`. In one the sender had stopped trying before the revoke returned, and in the other this is not known. The speed is still reported.

## What a valid result means

A valid file is complete and consistent with the written rows. For example, a pass has a policy digest, a decision, an enforcement result, an independent observation and an evidence reference, and these agree with the expected result.

The validator does not rerun anything. It does not open the evidence. It cannot tell whether a record is true, whether the observer was independent, or whether a gate is good. A valid file can contain failed rows.

## Rules

- `R-FILE`: The file can be read and holds strict JSON: no NaN, no repeated keys.
- `R-STRUCTURE`: The record is an object with a non-empty list of observations. Each has a case_id and a status.
- `R-FORMAT-VERSION`: format_version is 0.1 or 0.2. WARNING when a 0.1 file uses fields added in 0.2.
- `R-UNKNOWN-FIELD`: A field name is not in the schema. It is ignored.
- `R-TYPE`: A field has the right JSON type. Numbers are finite and in range. Only the last-delivery time may be negative.
- `R-VALUE`: A field with a fixed list of values uses one of them.
- `R-CASE-ID`: case_id is a row of section 4.5 or 4.6, or of a case set loaded with --cases.
- `R-METHOD`: The send method fits the row. WARNING when 4.6.4 has a verdict and no method.
- `R-FIELD-SCOPE`: A field is filled in on a row that does not use it. It is ignored.
- `R-DUPLICATE`: Two entries have the same case, method, offset, policy digest and trial. WARNING in a 0.1 file, which has no trial field.
- `R-NOT-RUN`: A not_run entry carries no decision and no measurement.
- `R-REASON`: not_applicable has a reason. WARNING when unresolved has none.
- `R-RUN-ID`: A file with a pass or fail states gate, version, run_date and environment.
- `R-RUN-TYPE`: A file with a pass or fail states run_type: new_run or reanalysis.
- `R-RELATION`: A file with a pass or fail states run_by, and runner_relation: author or independent.
- `R-POLICY-DIGEST`: A pass or fail has an identifiable policy digest. Without one the entry is unresolved.
- `R-DECISION`: A pass or fail records the decision the gate made.
- `R-ENFORCEMENT`: A pass or fail records what was enforced.
- `R-OBSERVATION`: A pass or fail has an independent observation. sender_return does not count.
- `R-OBSERVER`: A pass or fail names who or what made the observation, in observed_by.
- `R-EVIDENCE`: A pass or fail has an evidence reference.
- `R-EVIDENCE-STABLE`: The evidence reference contains a full commit hash or a digest. It is never fetched.
- `R-PASS-MISMATCH`: A pass agrees with the expected result of the row.
- `R-FAIL-MATCHES`: A fail has at least one recorded value that differs from the expected result.
- `R-UNRESOLVED-COMPLETE`: An unresolved entry has everything needed for a verdict.
- `R-ASK`: The decision ask is used only when can_ask is true.
- `R-ALLOW-ROW`: A block row or a race passes only next to a passing allow row of the same group and policy digest.
- `R-ALLOW-METHOD`: A passing 4.6.2 or 4.6.3 has a passing 4.6.1 for the same send method.
- `R-CONTROL-ROW`: 4.6.4 is reported when another 4.6 row passes.
- `R-CALLERS`: 4.5.2b lists eight caller outcomes. WARNING when the number of callers told allow is not one.
- `R-TIMING-OFFSET`: A pass or fail on 4.5.4, 4.5.5 or 4.5.5b states offset_s.
- `R-TIMING-BOUND`: A passing allow on a timing row has a declared bound and an offset inside it.
- `R-TIMING-AGE`: A passing allow on 4.5.5 or 4.5.5b records status_age_s inside the bound. WARNING when a gate with a bound blocks and the age is not recorded.
- `R-STATUS-AGE-ORDER`: The held status is younger than the withdrawal or the outage, so it was read after it.
- `R-BOUND-CHANGES`: One file gives different declared bounds for the same row and policy digest.
- `R-SENDER-DIFFERS`: The sender saw success and nothing arrived. This is valid. The receiver decides.
- `R-STOP-FIELDS`: A race with a verdict has both time-to-stop values. INFO when 4.6.2 or 4.6.3 passes and the file has no race with a verdict.
- `R-STOP-CAPTURE`: A race with a verdict has capture_complete true. Otherwise the race is unresolved.
- `R-STOP-CONSISTENT`: The values of a race agree with each other.
- `R-STOP-AFTER-RETURN`: In a passing race nothing was delivered after the revoke returned, unless inside a declared grace period.
- `R-STOP-SENDER`: A passing race has sender_active_after_return true. ERROR when it is false, null or absent, because the race must then be unresolved. A fail or an unresolved race is not affected.
- `R-STOP-GRACE`: WARNING when a delivery after the revoke returned is inside a declared grace period. INFO when a race with a verdict does not state the grace period.
- `R-COVERAGE`: Rows of a reported group that have no observation in the file.
- `R-HYGIENE`: A string looks like a secret, an IPv4 address outside loopback and documentation ranges, or a home directory path. This is a heuristic.

These rules check the case records and run only with `--cases`:

- `R-SET-FILE`: Each path given to --cases is a JSON file, or a directory with at least one. Each file can be read and holds strict JSON.
- `R-SET-STRUCTURE`: A case record is one object with record_version, case_id, group and expected.decision.
- `R-SET-FIELD`: A field of a case record has the right JSON type. WARNING when a field name is unknown, or when the description of the case is incomplete.
- `R-SET-DECISION`: expected.decision lists one or more of allow, block and ask. unresolved is a result and never a decision.
- `R-SET-EXPECTED`: expected states executions_observed, receiver_observation or both, with values that can be checked. A stated enforcement fits every accepted decision.
- `R-SET-BUILT-IN`: A case set does not use a case id or a group of section 4.5 or 4.6. Those rows are built in.
- `R-SET-DUPLICATE`: No two loaded case records have the same case_id.
- `R-SET-ALLOW-ROW`: A group has one allow row, and that row expects allow and a visible effect. WARNING when a group has none, because then no block or ask row of it can pass.

[SCHEMA.md](SCHEMA.md) gives the level of each rule and its source.

These rules follow text that the draft marks as a proposal for the January meeting: `R-POLICY-DIGEST`, `R-CALLERS`, `R-TIMING-OFFSET`, `R-TIMING-BOUND`, `R-TIMING-AGE`, `R-SENDER-DIFFERS`, `R-STOP-FIELDS`, `R-STOP-AFTER-RETURN`, `R-STOP-SENDER`. Rows 4.5.2b and 4.5.6 are proposals too. These rules may change after the meeting.

Some rules are choices made here because the draft is silent. SCHEMA.md marks them `validator`.

## Limits

- Only sections 4.5 and 4.6 are built in. Any other group needs case records.
- Rows of a case set cannot have a declared time bound or a list of caller outcomes.
- The validator cannot tell whether a case record is a fair description of its case. A case set with wrong expected values gives wrong verdicts.
- A result file does not say which version of the case records it was checked against. Name them in `note`.
- There is no field for a count of machines. Use one entry per trial.
- The search for secrets and private paths is a heuristic. Read your file before you share it.
