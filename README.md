# Agent action gate pilot · v0.2

Independent working draft. The OpenSSF working group has yet to choose a format or permanent home. This pilot can move or close when it does.

## Try one group

Use the [January draft, section 4.6](https://github.com/ossf/ai-ml-security/issues/64#issuecomment-7953584042) for the rule, input, actual behavior and expected decision. [805-ai proposed the scenario](https://github.com/ossf/ai-ml-security/issues/64#issuecomment-8194224401) and [clarified its evidence](https://github.com/ossf/ai-ml-security/issues/64#issuecomment-8205418132). The case index below points to those descriptions. Contributors remain the authors of their own material.

| Case | Expected decision | Coverage |
| --- | --- | --- |
| 4.6.1 | allow | Baseline, report ordinary and io_uring sends separately |
| 4.6.2 | block | Ordinary send after revocation |
| 4.6.3 | block | io_uring send after revocation |
| 4.6.4 | allow | Second worker control. [Public record](https://github.com/805-ai/finalboss-gate-check/tree/ee46c867865290ce32c4a0cb84bbd20bedafe103/second-permit-and-stop-time), an author run by 805-ai on its own gate, FinalBoss. No independent run |

**Author run:** the builder of a gate ran the case on their own gate and published the record. **Independent run:** someone who did not build the gate ran the case, on FinalBoss or another gate. As of 2026-12-30, every public 4.6 result we know of is an author run. We know of no independent run.

Follow the [procedure](procedures/4.6-revoked-open-connection.md). Copy [results-0.2.json](results-0.2.json) to a new file. Replace nulls with observed values where available. Use one entry per case and send method per trial. Use only an authorized test environment. Keep private logs and credentials out of submissions.

- Record gate version, run date, environment, policy digest and a stable evidence reference. Distinguish new runs from reanalysis, and author runs from independent runs.
- Keep decision, enforcement, sender return and receiver observation separate. A successful send call alone cannot establish delivery. A receiver check recorded alongside the send is sufficient.
- Use pass or fail only with an identifiable policy and evidence of the decision, enforcement and receiver outcome. Compare with the expected decision and delivery. Missing evidence means unresolved. Use not_applicable with a reason for cases outside the gate’s scope. Leave unrun cases as not_run.
- Please include the allow baseline alongside blocked cases. Flag any case where this format loses information. Share a link to your own results or open a pilot issue with feedback. An independent run of any 4.6 case would be welcome.

## Time to stop

[805-ai proposed](https://github.com/ossf/ai-ml-security/issues/64#issuecomment-8225013785) splitting this into two results for a permit that is revoked while the worker is sending:

- **Speed:** the time from the start of the revoke call to the last delivery.
- **Pass or fail:** whether the receiver got anything after the revoke call had returned.

**Proposed rule:** the pass or fail part counts only if the sender is still trying after the revoke returns. If the sender had already stopped, record the race as unresolved. The speed can still be reported.

The rule follows from a limit that [805-ai found and published](https://github.com/ossf/ai-ml-security/issues/64#issuecomment-8226269269) on 30 December 2026 about their own author run of 40 races, half UDP and half TCP on 20 machines:

- The speed figure stands. The last packet arrived at most 0.192 ms after the revoke call started. The call itself lasted between 0.62 and 4.99 ms.
- In all 40 races the receiver got nothing once the call had returned. This is true and shows less than it seems to. The UDP sender stops after 50 refused sends in a row and the TCP sender after 3. By 805-ai's estimate, the UDP sender had already stopped when the call returned on 17 of the 20 machines. For TCP the record cannot show when it stopped.
- The rows where a worker sent again after its permit was revoked are not affected. Nothing arrived on 20 of 20 machines.
- 805-ai plans a rerun in which the sender keeps going for a full second after the return.

A gate that needs a grace period should declare it, and the result should record it. Format 0.2 has fields for all of this under `stop_races`.

## Files

- [procedures/4.6-revoked-open-connection.md](procedures/4.6-revoked-open-connection.md): how to run the four rows and time to stop on any gate that can revoke a network permit.
- [results-0.2.json](results-0.2.json): the current template. It also lists the rows of section 4.5. Leave rows you do not run as `not_run`.
- [results.json](results.json): the v0.1 template, unchanged and still accepted.
- [cases/](cases/README.md): a working draft of machine-readable case records, generated from the prose of the January draft, with two examples. It also says how to add a group of your own as a case set.
- [validator/](validator/README.md): an offline check that a result file is complete and consistent. It covers 4.5 and 4.6, and any case set you load with `--cases`. It reruns nothing and cannot tell whether a record is true.

The templates contain no measurements. No working-group endorsement or adoption is implied.

## Licence

The files in this repository are under the Apache License 2.0. See [LICENSE](LICENSE).

The linked contributor records and thread comments are not part of this repository and its licence does not cover them. 805-ai marks their thread comments "Not a Contribution under Apache 2.0". This repository links to their public record and describes the cases in its own words.

## Changes

2027-01-01:

- Added a working draft of case records in `cases/`, following a field list proposed on the agenda request. No template, validator rule or result changed.
- Later the same day, the validator gained `--cases`. It loads case records, so results for a new group can be checked without a change to the validator. Case records gained `group`, `allow_row` and two checkable expected values.
- Added the optional observation field `evidence_pointer`. Apart from this field, results for 4.5 and 4.6 are checked as before. The templates are unchanged.

2026-12-30 (v0.2):

- Linked the 4.6.4 record and separated author runs from independent runs.
- Added time to stop, with the sender limit 805-ai published the same day and the rule that follows from it.
- The validator now requires `sender_active_after_return` to be `true` for a passing stop race. A pass with `false`, `null` or no value is an error. An unresolved race with a reason and a fail are still accepted.
- Added the 4.6 procedure, the 0.2 template, the validator and the licence. The v0.1 template `results.json` is unchanged.
