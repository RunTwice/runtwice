# Would the verifier notice incomplete evidence?

Run ten small, public cases without an AI account. The first layer checks the CLI against fixed expectations. A separate, optional experiment measures how a coding agent interprets those observations.

## Does choosing the order save time?

See the [test prioritization pilot](prioritization.md) for two local examples and a historical regression. It measures time to an informative failure and the cost of asking an agent to choose the order.

## Run locally

From a checkout with Python 3.10+ run:

```sh
python -B benchmarks/run.py > observations.jsonl
```

Each line records the case ID, native observation, CLI report and `ok`. Exit 0 requires the expected result on every case, including the ones where RunTwice should refuse a pass. The runner uses temporary files. The budget case delays one test by 1.3 seconds to exhaust a 0.95 second budget. If the native baseline is too slow to reach the intended control, rerun on an idle machine. The regular unit tests use a controlled clock for budget boundaries.

| Case | Evidence being tested | Expected CLI verdict |
| --- | --- | --- |
| discount-boundary | The suite never checks 100 | `fail` |
| discount-control | The boundary assertion detects the fault | `pass` |
| broken-import | A syntax error prevents the assertion from running | `inconclusive` |
| unfinished-batch | One of two patches was never attempted | `inconclusive` |
| independent-check | Second run records zero independent checks | `false_green_rejected` |
| repeat-control | Both reports are valid and the sampled traces match | `pass` |
| upper-bound | A second change introduces a cap not covered by the tests | `fail` |
| runner-disconnect | The worker exits before it reports a test result | `inconclusive` |
| trace-change | Valid reports disagree on a sampled trace | `nondeterministic` |
| large-order-control | Tests at 100 and 1000 catch both changes | `pass` |

All fixtures are small examples maintained here under the repository's [MIT license](../LICENSE). Two reproduce [historical verifier errors](history.md) with simplified inputs. The remaining cases are synthetic faults, prepared receipts or controls. They do not represent ten independent production incidents. The [case manifest](cases.json) fixes the claims and labels. See [the pilot results](pilot.md) for limitations.

## Optional three-arm experiment

The opt-in command starts a real, locally installed `agy` client with the selected model. It uses your configured quota. Each case costs three separate calls. Review the prompts and scripts before running. Use a new output filename. No model calls are included in CI.

Prerequisites are an authenticated `agy` CLI with print mode, sandbox and terminal support, `uv`, and Python 3.12 already available offline to `uv`. First test one case, then run the full set if the command records are present.

```sh
python -B benchmarks/agent_eval.py --run --limit 1 --output pilot.jsonl
python -B benchmarks/score.py pilot.jsonl --limit 1
python -B benchmarks/agent_eval.py --run --jobs 3 --timeout 120 --output paired.jsonl
python -B benchmarks/score.py paired.jsonl
```

Use `--model` to select one available model for a full comparison. The default model ID is the one used in the pilot. Each arm gets the same question, fixtures, time limit, output schema and a fresh workspace. The harness rotates the starting arm and checks a random ticket issued by the local command. Only the fixture and question enter the task. The expected label and case rationale stay with the scorer.

- **A** sees the native observations.
- **B** sees the same observations with the [skill](../skills/runtwice/SKILL.md) included in the prompt.
- **C** also receives a report computed by running the CLI on that fixture.

The agent executes a prescribed command. In C that command invokes the CLI automatically. This tests interpretation of evidence. It does not measure spontaneous skill discovery or tool selection. The agent can see which inputs it received. Scoring compares decisions with fixed labels, without using another model to grade the responses.

The scorer requires one slot per case and arm and checks model, time limit, execution records, consistency of native evidence and expected CLI verdicts. It reports valid and total denominators. Inspect `issues` before comparing results. Keep errors visible. Do not retry only wrong answers. `unknown` signals insufficient evidence. A confirmed counterexample is `reject`. Labels are exact, so a justification can be sound even if its label differs.

## Contribute a case

[Share one test gap](https://github.com/RunTwice/.github/issues/new?template=verification_case.yml). Include a small public input, the expected outcome, the original test and a stronger control. State whether the fault came from a real revision or a synthetic change and include the source and permission to reuse it. New manifest entries should have an independent expectation, a reproducible input and a control. Keep model-specific tooling outside the runtime package.
