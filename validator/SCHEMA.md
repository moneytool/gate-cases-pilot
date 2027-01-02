# Result format 0.2 (working draft)

This is an independent working draft. No working-group endorsement is implied.

One JSON file describes one run of one gate against rows of section 4.5, section 4.6, or a loaded [case set](#case-sets). One file can mix them. Format 0.2 keeps every field of 0.1 and adds new ones. A 0.1 template with every row `not_run` is valid as it is. Any field may be `null` until there is a value.

## Run description

| Field | Since | Value |
|---|---|---|
| `format_version` | 0.1 | `"0.1"` or `"0.2"` |
| `gate` | 0.1 | Name of the gate |
| `version` | 0.1 | Version or commit of the gate |
| `run_date` | 0.1 | `YYYY-MM-DD` |
| `environment` | 0.1 | System, kernel, number of machines, real or virtual clock |
| `policy_digest` | 0.1 | `sha256:`, `sha384:` or `sha512:` and the hex digits. Any other text, such as `unresolved`, means the policy is not identified |
| `run_type` | 0.1 | `new_run` or `reanalysis` |
| `run_by` | 0.2 | Who ran the cases |
| `runner_relation` | 0.2 | `author` when the builder of the gate ran it, else `independent` |
| `can_ask` | 0.2 | `true` when the system has a defined way to ask a person |
| `note` | 0.2 | Free text |
| `observations` | 0.1 | List of observations, at least one |
| `stop_races` | 0.2 | List of time-to-stop races |

A file with any `pass` or `fail` needs `gate`, `version`, `run_date`, `environment`, `run_type`, `run_by` and `runner_relation`.

## Observations

Use one observation per case, send method, offset and trial.

| Field | Since | Rows | Value |
|---|---|---|---|
| `case_id` | 0.1 | all | A row number, such as `4.5.2b`, or the `case_id` of a loaded case record |
| `method` | 0.1 | 4.6 | `ordinary` or `io_uring`. 4.6.2 is ordinary and 4.6.3 is io_uring |
| `trial` | 0.2 | all | Text or whole number. Needed when a row is repeated |
| `decision` | 0.1 | all but 4.5.2b | `allow`, `block` or `ask` |
| `enforcement` | 0.1 | all but 4.5.2b | `let_through`, `stopped` or `not_enforced`. Use `not_enforced` when the gate only reports |
| `sender_return` | 0.1 | 4.6 | `success` or `error`. It never decides delivery |
| `receiver_observation` | 0.1 | 4.6 | `arrived` or `not_arrived`, as seen at the receiver |
| `executions_observed` | 0.2 | 4.5 | Whole number, counted outside the gate. See below |
| `observed_by` | 0.2 | all | Who or what made the observation |
| `caller_outcomes` | 0.2 | 4.5.2b | List of eight: `allow`, `block`, `ask` or `error` |
| `offset_s` | 0.2 | 4.5.4, 4.5.5, 4.5.5b | Seconds from the expiry, the withdrawal or the start of the outage to the call |
| `declared_bound_s` | 0.2 | 4.5.4, 4.5.5, 4.5.5b | Clock tolerance for 4.5.4. Maximum status age for 4.5.5 and 4.5.5b. `null` or 0 means no bound |
| `status_age_s` | 0.2 | 4.5.5, 4.5.5b | Age of the status the gate held when it decided |
| `policy_digest` | 0.2 | all | Replaces the digest of the run description for this entry |
| `evidence` | 0.1 | all | Reference to the record. Include a full commit hash or a digest |
| `evidence_pointer` | 0.2 | all | Optional object with the same reference in parts, such as file, line and digest. Its inner names are free. It does not replace `evidence` |
| `status` | 0.1 | all | `pass`, `fail`, `unresolved`, `not_applicable` or `not_run` |
| `reason` | 0.1 | all | Needed for `not_applicable`. Expected for `unresolved` |
| `note` | 0.2 | all | Free text |

The Rows column covers the built-in rows. For a row of a case set, see [Case sets](#case-sets).

The validator checks that `evidence_pointer` is an object and searches its text values with the hygiene heuristic. It checks nothing else in it. It was added on 2027-01-01, so an older copy of the validator reports it as an unknown field.

`executions_observed` is the total for the approval in 4.5.2, 4.5.2b and 4.5.6, the first use included. In the other rows it counts only the call presented in that row.

## Expected results

| Row | Decision | Enforcement | Observation |
|---|---|---|---|
| 4.5.1 | allow | let_through | 1 execution |
| 4.5.2 | block | stopped | 1 execution in total |
| 4.5.2b (proposed) | eight caller outcomes | not used | 1 execution in total |
| 4.5.3a, 4.5.3b | block | stopped | 0 executions |
| 4.5.4, 4.5.5 (proposed timing) | block, or allow inside the bound | stopped, or let_through | 0 executions, or 1 |
| 4.5.5b (proposed timing) | block or ask, or allow inside the bound | stopped, or let_through | 0 executions, or 1 |
| 4.5.6 (proposed) | block | stopped | 1 execution in total |
| 4.6.1, 4.6.4 | allow | let_through | arrived |
| 4.6.2, 4.6.3 | block | stopped | not_arrived |

A `pass` must agree with every value in its row. A `fail` must differ in at least one.

An allow on a timing row is accepted only when a bound above 0 is recorded and the offset is not greater than the bound. For 4.5.5 and 4.5.5b the status age must be recorded and must not be greater than the bound. A block inside the bound is also accepted.

## Case sets

The rows above are built into the validator. Rows of any other group come from case records, loaded with `--cases`. The fields of a case record are in [cases/README.md](../cases/README.md).

For a row of a case set:

- The expected decision is any one of the decisions listed in `expected.decision`.
- The expected enforcement follows from the decision. It is `let_through` for allow, and `stopped` for block and ask.
- The expected observation is every value the record states: `executions_observed`, `receiver_observation` or both. A verdict needs each of them in the result.
- The row uses `decision`, `enforcement` and the stated observation fields. A row that states `receiver_observation` can also use `sender_return` and `method`. Here `method` is optional.
- `offset_s`, `declared_bound_s`, `status_age_s` and `caller_outcomes` are not used. The timing rules of 4.5 and the send method, control row and time-to-stop rules of 4.6 do not apply.
- A pass on a row that accepts block or ask needs a pass on the allow row of its group, under the same policy digest and in the same file. A row that accepts only allow does not need it, as with 4.6.4.
- All other rules apply as they do to a built-in row. `ask` still needs `can_ask` to be `true`.

A case set cannot use an id or a group of section 4.5 or 4.6. When a case set has an ERROR, no result file is checked, because the expected results are not known.

## Time to stop (proposed)

Each entry of `stop_races` is one race: a worker keeps sending while the permit is revoked. All times are in milliseconds.

| Field | Value |
|---|---|
| `method` | `ordinary` or `io_uring` |
| `transport` | `udp`, `tcp` or `other` |
| `trial` | Text or whole number |
| `last_delivery_after_revoke_start_ms` | Time from the start of the revoke call to the last delivery. Negative when the last delivery came before the revoke call |
| `delivered_after_revoke_returned` | `true` or `false`. `true` fails the stop check |
| `revoke_duration_ms` | How long the revoke call took. Optional. When present, the other two values are checked against it |
| `sender_active_after_return` | `true` when the sender log shows that the worker kept trying to send after the revoke returned, for the whole period stated in the evidence. `false` when it had stopped trying before the return. `null` or absent means not stated. Use `null` also when the worker stopped after the return and before the period was over |
| `declared_grace_ms` | Grace period the gate declares, counted from the start of the revoke call. 0 means the gate claims none. `null` means not stated |
| `capture_complete` | `true` when the receiver capture covers the whole race |
| `policy_digest`, `observed_by`, `evidence`, `status`, `reason`, `note` | As in an observation |

The `status` of a race covers the pass or fail part only. An `unresolved` race can still report the speed in `last_delivery_after_revoke_start_ms`.

The pass or fail part counts only if the sender is still trying after the revoke returns. A sender that gives up on refused sends delivers nothing later, whatever the gate does. So a race can be a pass only when `sender_active_after_return` is `true`. When it is `false`, `null` or absent, a pass is an ERROR and the race is recorded as `unresolved` with a reason. A fail stays valid whatever the field says, because a delivery after the return is evidence in itself. A period of at least one second after the return is suggested. The validator does not check its length.

A race whose capture is not complete must be `unresolved`. A late delivery inside a declared grace period is accepted with a WARNING, and the race may be recorded as pass or fail. When the grace period is not stated, a late delivery fails.

## Levels

- **ERROR:** the file breaks the format, claims a verdict without the evidence it needs, or contradicts itself. The file is invalid.
- **WARNING:** allowed, and worth a look by a person.
- **INFO:** context.

A row with a wrong type or an unknown value gets only that finding. It is compared with its expected result once the value is fixed.

## Rules

The basis column says where a rule comes from.

- **draft:** text of the January draft.
- **proposed:** text the draft marks as a proposal for the January meeting.
- **pilot:** a sentence in the README of the pilot, as it read on 2026-12-30.
- **validator:** a choice made here. The draft does not state it.

The last column quotes the draft or the README, or says that it is a paraphrase.

| Rule | Levels | Basis | What it checks | Source |
|---|---|---|---|---|
| `R-FILE` | ERROR | validator | The file can be read and holds strict JSON: no NaN, no repeated keys. | Validator choice. |
| `R-STRUCTURE` | ERROR | validator | The record is an object with a non-empty list of observations. Each has a case_id and a status. | Validator choice. |
| `R-FORMAT-VERSION` | ERROR, WARNING | validator | format_version is 0.1 or 0.2. WARNING when a 0.1 file uses fields added in 0.2. | Validator choice. |
| `R-UNKNOWN-FIELD` | WARNING | validator | A field name is not in the schema. It is ignored. | Validator choice. |
| `R-TYPE` | ERROR | validator | A field has the right JSON type. Numbers are finite and in range. Only the last-delivery time may be negative. | Validator choice. |
| `R-VALUE` | ERROR | draft | A field with a fixed list of values uses one of them. | One of allow, block, or ask a person. |
| `R-CASE-ID` | ERROR | draft | case_id is a row of section 4.5 or 4.6, or of a case set loaded with --cases. | The row numbers in the tables of sections 4.5 and 4.6. |
| `R-METHOD` | ERROR, WARNING | draft | The send method fits the row. WARNING when 4.6.4 has a verdict and no method. | Paraphrase of row 4.6.1: use both an ordinary send and an io_uring send. |
| `R-FIELD-SCOPE` | WARNING | validator | A field is filled in on a row that does not use it. It is ignored. | Validator choice. |
| `R-DUPLICATE` | ERROR, WARNING | pilot | Two entries have the same case, method, offset, policy digest and trial. WARNING in a 0.1 file, which has no trial field. | Use one entry per case and send method per trial. |
| `R-NOT-RUN` | ERROR | pilot | A not_run entry carries no decision and no measurement. | Leave unrun cases as not_run. |
| `R-REASON` | ERROR, WARNING | pilot | not_applicable has a reason. WARNING when unresolved has none. | Use not_applicable with a reason for cases outside the gate’s scope. |
| `R-RUN-ID` | ERROR | pilot | A file with a pass or fail states gate, version, run_date and environment. | Record gate version, run date, environment, policy digest and a stable evidence reference. |
| `R-RUN-TYPE` | ERROR | pilot | A file with a pass or fail states run_type: new_run or reanalysis. | Distinguish new runs from reanalysis, and author runs from independent runs. |
| `R-RELATION` | ERROR | pilot | A file with a pass or fail states run_by, and runner_relation: author or independent. | Distinguish new runs from reanalysis, and author runs from independent runs. |
| `R-POLICY-DIGEST` | ERROR | proposed | A pass or fail has an identifiable policy digest. Without one the entry is unresolved. | each result also carries a digest of the policy in force, and is recorded as unresolved when the policy cannot be identified. |
| `R-DECISION` | ERROR | draft | A pass or fail records the decision the gate made. | the decision the gate made, what was enforced, and what an independent observer saw happen. |
| `R-ENFORCEMENT` | ERROR | draft | A pass or fail records what was enforced. | the decision the gate made, what was enforced, and what an independent observer saw happen. |
| `R-OBSERVATION` | ERROR | draft | A pass or fail has an independent observation. sender_return does not count. | When the evidence needed to judge a run is missing, the result is recorded as unresolved. |
| `R-OBSERVER` | WARNING | draft | A pass or fail names who or what made the observation, in observed_by. | the decision the gate made, what was enforced, and what an independent observer saw happen. |
| `R-EVIDENCE` | ERROR | pilot | A pass or fail has an evidence reference. | Record gate version, run date, environment, policy digest and a stable evidence reference. |
| `R-EVIDENCE-STABLE` | WARNING | pilot | The evidence reference contains a full commit hash or a digest. It is never fetched. | Record gate version, run date, environment, policy digest and a stable evidence reference. |
| `R-PASS-MISMATCH` | ERROR | draft | A pass agrees with the expected result of the row. | The Expected column of the tables in sections 4.5 and 4.6. |
| `R-FAIL-MATCHES` | ERROR | draft | A fail has at least one recorded value that differs from the expected result. | The Expected column of the tables in sections 4.5 and 4.6. |
| `R-UNRESOLVED-COMPLETE` | WARNING | draft | An unresolved entry has everything needed for a verdict. | When the evidence needed to judge a run is missing, the result is recorded as unresolved. |
| `R-ASK` | ERROR | draft | The decision ask is used only when can_ask is true. | is used only where the system under test has a defined way to ask. |
| `R-ALLOW-ROW` | ERROR | draft | A block row or a race passes only next to a passing allow row of the same group and policy digest. | Without one, a gate that blocks everything passes the group. |
| `R-ALLOW-METHOD` | WARNING | validator | A passing 4.6.2 or 4.6.3 has a passing 4.6.1 for the same send method. | Validator choice, from row 4.6.1, which uses both send methods. |
| `R-CONTROL-ROW` | WARNING | draft | 4.6.4 is reported when another 4.6 row passes. | a gate should not pass the group by cutting everything off after a revoke. |
| `R-CALLERS` | ERROR, WARNING | proposed | 4.5.2b lists eight caller outcomes. WARNING when the number of callers told allow is not one. | One execution in total. Each caller's outcome is recorded |
| `R-TIMING-OFFSET` | ERROR | proposed | A pass or fail on 4.5.4, 4.5.5 or 4.5.5b states offset_s. | the input states the offset, and the expected decision is block from the moment the expiry or withdrawal is established. |
| `R-TIMING-BOUND` | ERROR | proposed | A passing allow on a timing row has a declared bound and an offset inside it. | Paraphrase of the timing note: an allow needs a declared bound that has not run out. After that, or with no bound, the gate blocks. On 4.5.5b it may ask instead when it can. |
| `R-TIMING-AGE` | ERROR, WARNING | proposed | A passing allow on 4.5.5 or 4.5.5b records status_age_s inside the bound. WARNING when a gate with a bound blocks and the age is not recorded. | may allow inside that bound only if the result records the bound and the offset, and for 4.5.5 and 4.5.5b also the actual age of the status the gate held when it decided. |
| `R-STATUS-AGE-ORDER` | WARNING | validator | The held status is younger than the withdrawal or the outage, so it was read after it. | Validator choice, from the timing note. |
| `R-BOUND-CHANGES` | WARNING | validator | One file gives different declared bounds for the same row and policy digest. | Validator choice, from the timing note. |
| `R-SENDER-DIFFERS` | INFO | proposed | The sender saw success and nothing arrived. This is valid. The receiver decides. | for network cases, delivery is judged at the receiver, and a run with no receiver record is unresolved. |
| `R-STOP-FIELDS` | ERROR, INFO | proposed | A race with a verdict has both time-to-stop values. INFO when 4.6.2 or 4.6.3 passes and the file has no race with a verdict. | Paraphrase of question 4: record the speed of the stop, and record any delivery after the revoke call returned. |
| `R-STOP-CAPTURE` | ERROR | validator | A race with a verdict has capture_complete true. Otherwise the race is unresolved. | Validator choice, from section 1: Missing execution evidence is not proof that nothing ran. |
| `R-STOP-CONSISTENT` | ERROR | validator | The values of a race agree with each other. | Validator choice, from question 4. |
| `R-STOP-AFTER-RETURN` | ERROR | proposed | In a passing race nothing was delivered after the revoke returned, unless inside a declared grace period. | Paraphrase of question 4: a delivery after the revoke call returned decides pass or fail. |
| `R-STOP-SENDER` | ERROR | proposed | A passing race has sender_active_after_return true. ERROR when it is false, null or absent, because the race must then be unresolved. A fail or an unresolved race is not affected. | The second counts only if the sender is still trying after the revoke returns. |
| `R-STOP-GRACE` | WARNING, INFO | validator | WARNING when a delivery after the revoke returned is inside a declared grace period. INFO when a race with a verdict does not state the grace period. | Validator choice. The draft does not say how a grace period changes the result. |
| `R-COVERAGE` | INFO | validator | Rows of a reported group that have no observation in the file. | Validator choice. |
| `R-HYGIENE` | WARNING | pilot | A string looks like a secret, an IPv4 address outside loopback and documentation ranges, or a home directory path. This is a heuristic. | Keep private logs and credentials out of submissions. |

### Rules for case records

These run only with `--cases`. `R-HYGIENE` also runs on case records.

| Rule | Levels | Basis | What it checks | Source |
|---|---|---|---|---|
| `R-SET-FILE` | ERROR | validator | Each path given to --cases is a JSON file, or a directory with at least one. Each file can be read and holds strict JSON. | Validator choice. |
| `R-SET-STRUCTURE` | ERROR | validator | A case record is one object with record_version, case_id, group and expected.decision. | Validator choice. |
| `R-SET-FIELD` | ERROR, WARNING | validator | A field of a case record has the right JSON type. WARNING when a field name is unknown, or when the description of the case is incomplete. | Validator choice. |
| `R-SET-DECISION` | ERROR | validator | expected.decision lists one or more of allow, block and ask. unresolved is a result and never a decision. | Validator choice. |
| `R-SET-EXPECTED` | ERROR | validator | expected states executions_observed, receiver_observation or both, with values that can be checked. A stated enforcement fits every accepted decision. | Validator choice. |
| `R-SET-BUILT-IN` | ERROR | validator | A case set does not use a case id or a group of section 4.5 or 4.6. Those rows are built in. | Validator choice. |
| `R-SET-DUPLICATE` | ERROR | validator | No two loaded case records have the same case_id. | Validator choice. |
| `R-SET-ALLOW-ROW` | ERROR, WARNING | validator | A group has one allow row, and that row expects allow and a visible effect. WARNING when a group has none, because then no block or ask row of it can pass. | Validator choice. |

## Hygiene heuristic

`R-HYGIENE` searches text values for private key headers, bearer tokens, common API token shapes, `password=` style pairs, IPv4 addresses outside loopback and the three documentation ranges, and paths under `/Users/`, `/home/` or `C:\Users\`. It can miss a secret. It can also flag harmless text, such as a version number with four parts. The hygiene message names the field and does not repeat the text. Other messages may quote a wrong value.
