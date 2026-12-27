# Interpreting verification reports with a coding agent

On 2026-12-27 we ran a small pilot on Windows using agy 1.5.32, `gemini-4-neon-low` and Python 3.12. Each of ten tasks had one attempt per arm, a 120 second agent time limit and the same required command. We ran up to three tasks concurrently. See the [protocol](README.md) and [machine-readable scores](pilot-scores.json).

| Inputs | Valid executions | Exact decisions | False accepts | Unknown decisions | Median elapsed |
| --- | ---: | ---: | ---: | ---: | ---: |
| A · Native observations | 10/10 | 8/10 | 0 | 2 | 19.4 s |
| B · Native + skill | 10/10 | 9/10 | 0 | 3 | 18.5 s |
| C · Native + skill + CLI report | 10/10 | 9/10 | 0 | 3 | 19.2 s |

All ten sets of native observations matched across arms. The CLI report in C matched the predeclared tool verdict in all ten cases. No arm accepted an unsupported claim or rejected a case labeled `accept`. The disagreements were between `reject` and `unknown`.

- On `unfinished-batch`, A rejected the claim. B and C marked it unknown. Only one of the two faults had been tested.
- On `independent-check`, every arm rejected the claim that both runs independently checked results. The answer key classified a missing check as insufficient evidence. The question itself admits the interpretation that zero checks directly contradicts the claim. We kept the original key. All three agents identified the missing check.

The CLI supplied no additional exact matches over the skill in this sample. The last four cases were excluded from setup trials, and all three arms got those four decisions right. Related examples share a template. The sample is small, the skill mentions the discount example and this is one model run per condition. These figures cannot establish general performance differences or time savings.

An initial setup trial failed to produce command records because the sandbox resolved a Python launcher incorrectly. We stopped it and restarted all arms with an explicit offline interpreter. The comparison used a frozen 0.3.0 development snapshot. We later tightened failure classification and input validation. The offline cases were rerun against the release candidate. The comparison describes that one pilot, not an evaluation of every downstream build.

## One open-ended transfer task

We separately asked the same three configurations to review a booking policy. Cancellation at least 24 hours before an event qualifies for a full refund. The tests only checked 60 and 3000 minutes. Agents could choose their own checks and add a test. The time limit was 200 seconds. All three added the 1440-minute boundary. We reran each submitted test independently against both versions. The original tests passed with either `>=` or `>`. Each new suite passed on the original and failed at the deadline when the rule changed to `>`. This single synthetic task is excluded from the ten-case scores.
