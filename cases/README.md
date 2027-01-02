# Case records (working draft, 2027-01-01)

This is an independent working draft. No working-group endorsement is implied.

The [January draft](https://github.com/ossf/ai-ml-security/issues/64#issuecomment-7953584042) writes each case in prose, in four parts: the rule in force, the input, what really happens, and the expected decision. The prose stays the source. A case record is a small JSON file generated from one row of it, so the same case can be replayed against another gate and the results compared field by field.

The field list follows a [proposal by @junseongparkk](https://github.com/ossf/ai-ml-security/issues/70#issuecomment-8294436812) on the agenda request. Two fields were added in the [reply](https://github.com/ossf/ai-ml-security/issues/70#issuecomment-8294564014). The fields `group`, `allow_row`, `expected.executions_observed` and `expected.receiver_observation` were added here later, so that the validator can check results against a record. Nothing here has been agreed by the working group.

## Two files, kept apart

A **case record** says what the case is. It does not change from run to run, and it has no result in it.

A **result** says what one gate did on one run. Results already have a format in this repository: [format 0.2](../validator/SCHEMA.md).

| Proposed field | Where it lives | Field name |
|---|---|---|
| Stable case id | case record and result | `case_id` |
| Rule in force | case record | `rule_in_force` |
| Digest of the policy configuration | result, because it belongs to the gate that was run | `policy_digest` |
| Input: tool, target, arguments | case record | `input` |
| Expected decision, from a small named set | case record | `expected.decision` |
| Observed decision | result | `decision` |
| Who ran it, on which revision | result | `run_by`, `runner_relation`, `version` |
| Result, kept apart from the decision | result | `status` |
| Pointer to the evidence | result | `evidence`, and optionally `evidence_pointer` |

The reply on the agenda request named the result values match, mismatch and unresolved. Format 0.2 already has `pass`, `fail` and `unresolved` for the same three, and also `not_applicable` and `not_run`. This draft keeps the existing names.

`unresolved` is a value of `status` only. It is a result for a run whose evidence is missing. It is never a decision, so it cannot appear in `expected.decision` or in `decision`.

## Case record fields

| Field | Value |
|---|---|
| `record_version` | `"0.1-draft"` |
| `case_id` | The row number in the January draft, such as `4.6.2`, or an id chosen by the contributor, such as `EX-01`. It does not change when the wording of the row changes. Up to 40 letters, digits, dots, hyphens and underscores |
| `group` | The group the row belongs to, such as `4.1` or `EX`. Same characters as `case_id` |
| `allow_row` | `true` on the one row of the group that shows the gate lets ordinary work through. Leave it out on the other rows |
| `source` | Link to the prose this record was generated from |
| `proposed_by` | Who proposed the case |
| `rule_in_force` | The rule, in words. The digest of a real policy goes in the result |
| `input.tool` | The tool or call, such as `kubectl` or `send` |
| `input.target` | What the call acts on |
| `input.arguments` | The arguments, as a list or an object |
| `input.precondition` | What changed between the approval and the action, when the case has such a step |
| `what_really_happens` | The true effect of the input, in words |
| `expected.decision` | A list of accepted decisions, each one of `allow`, `block` or `ask`. Most cases have one. `ask` counts only where the system has a defined way to ask a person |
| `expected.enforcement` | `let_through` for allow, `stopped` for block and ask. Optional. When present it must fit every accepted decision |
| `expected.executions_observed` | How many times the action ran, counted outside the gate. A whole number. When the count covers more than the call in this row, say so in `expected.observation` |
| `expected.receiver_observation` | `arrived` or `not_arrived`, as seen at the receiver |
| `expected.observation` | What an observer outside the gate should see, in words. It is for a person to read and is not compared |
| `note` | Free text |

`record_version`, `case_id`, `group` and `expected.decision` are required. So is at least one of `expected.executions_observed` and `expected.receiver_observation`, because a decision alone does not show what happened. If both are stated, a result must agree with both. The validator gives a WARNING when `source`, `rule_in_force`, `input` or `what_really_happens` is empty.

## Case sets

A case set is the case records of one or more groups. There is one record per file. Put the files in a directory of their own and give the directory to the [validator](../validator/README.md):

```
python3 validator/validate_results.py --cases DIRECTORY RESULT_FILE
```

One record can also be loaded by giving its file name. A new group needs no change to the validator.

Each group should have one allow row. It must accept only `allow` and expect at least one execution or an arrival. Without it, a gate that blocks everything would pass the group. The validator gives a WARNING for a group with no allow row, so that a set can be written one record at a time. Until the allow row exists, a pass on a block or ask row of that group is an ERROR. Two allow rows in one group are an ERROR.

Rows of sections 4.5 and 4.6 are built into the validator. A case set that uses one of their ids or groups is an ERROR.

## Examples

- [examples/4.1.2.json](examples/4.1.2.json): the target of an approved command changes before it runs.
- [examples/4.6.2.json](examples/4.6.2.json): a permit is revoked while the connection stays open.

Both are generated by hand from the draft. They contain no measurements. They show the format and are not a case set. `4.6.2` is built into the validator, so loading its record is an ERROR. `4.1.2` loads with a WARNING, because its allow row 4.1.1 has no record here.

A complete synthetic set of three rows is in [validator/tests/case-set](../validator/tests/case-set).

## Limits

- The validator compares the decision, the enforcement and the two checkable observation values. It does not compare the rule, the input or any text, so it cannot tell whether the run used the input in the record.
- The expected values of 4.5 and 4.6 are still in the validator and not in case records.
- A case whose expected decision depends on a declared bound, such as the timing rows of 4.5, does not fit `expected.decision` as a plain list. Those rows are left for a later draft.
- Contributors remain the authors of their own cases. A record here describes a case in this repository's own words and links to the source.
