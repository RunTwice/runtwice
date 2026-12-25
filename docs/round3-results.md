# How much time was spent waiting?

RunTwice exercised five newly selected public fixes and the earlier form-parser example. Each paired verification observed the declared failure on the original, a correct result on the candidate, normal operation on both, and an apparently correct result without the required trigger on both missed probes.

## Two calibrations with real waits

We built the original and corrected programs separately and ran them in parallel. The same binaries were replayed under virtual clocks. Each comparison below uses the longer actual test duration of the two concurrent wall runs, excluding build time. The last column measures a fresh invocation of the virtual comparison script including two serial test builds, Python startup and five parallel paired replays, with Go's dependency cache primed. It is the median of five such invocations. These target-only calibrations have distinct inputs from the broader three-probe checks where indicated.

| Scenario | Wall before | Wall after | Prebuilt virtual pair | Build and compare |
| --- | ---: | ---: | ---: | ---: |
| [Retry budget](../examples/backoff/README.md) | 901.11 s | 896.10 s | 3.24 ms | 1.012 s |
| [Unrelated timer removal](../examples/cron/README.md) | 629.83 s | 359.72 s | 3.94 ms | 1.117 s |

- [backoff 200](https://github.com/cenkalti/backoff/issues/200). A deliberately slow 890 s operation and a 6 s notification leave less than the planned 5 s delay inside the default 900 s budget. The original made two attempts and the fix stopped after one. Both clocks produced the same ordered events and public outcomes. The elapsed times describe this input. The upstream regression can use much shorter durations.
- [cron 206](https://github.com/robfig/cron/issues/206). The calibration schedules a six-minute job, removes an unrelated job at 270 seconds, and observes the first actual callback. The original was 270.199 s late and the fix was 0.088 s late. The paired virtual callbacks were exactly 270 s and 0 s late. The old Go module defaults to legacy timer channels that are incompatible with synctest. Both calibrated clock modes used modern channels. An additional legacy wall check yielded the same qualitative result. The main three-probe demonstration instead uses a simulated hour, with removal at minute 45 and callbacks at minutes 105 and 60.

These are reductions in waiting on explicitly chosen, reproducible inputs. They do not measure an improvement over upstream test suites, developer time, or CI throughput. Each real-clock comparison was observed once. Tests with actual clocks are opt-in via the two example scripts' `--wall` option.

## Offline preparation and paired CLI

Seconds on Linux x86-64, Go 1.26.3, Python 3.10.12 or 3.12.13. `prepare` is one local export of both subjects from cached Git objects. The next column is the first timed paired CLI call in the final verification series. The median uses the next five calls. Each call checks three probes per subject and includes the driver's compilation if needed, all processes, content hashes, and the checks of source provenance.

| Example | Local export | First timed pair | Repeat median |
| --- | ---: | ---: | ---: |
| [async-lru](../examples/async-lru/README.md) | 0.114 | 0.243 | 0.242 |
| [apscheduler](../examples/apscheduler/README.md) | 0.265 | 0.359 | 0.369 |
| [multica-calendar](../examples/multica-calendar/README.md) | 0.114 | 1.264 | 1.267 |
| [cron](../examples/cron/README.md) | 0.116 | 1.282 | 1.180 |
| [backoff](../examples/backoff/README.md) | 0.114 | 1.059 | 1.046 |
| [langbot](../examples/langbot/README.md) | 0.114 | 0.508 | 0.507 |

Go used a dedicated local build cache. Initial preparation of standard Go packages in an empty cache cost 11.053 s separately. A prior isolated Multica cold build exceeded the batch timeout. Prewarm the cache on small hosts. The table excludes cloning, provisioning interpreters and libraries, and authoring the experiments. The repeated timing series covers only components, without live services.

- [async-lru 797](https://github.com/aio-libs/async-lru/pull/797). A named pause and release ensure the old request fails after the new value was returned. The reread used three loads originally and two on the fix.
- [APScheduler 1103](https://github.com/agronholm/apscheduler/issues/1103). The user reported an hour-long stall. A scheduling pass computed 3,601 s before and 1 s after across a one-second UTC interval. The driver inspected the decision without running the loop for an hour. The upstream repair also uses frozen time.
- [Multica 13339](https://github.com/multica-ai/multica/pull/13339). At 14:10 UTC in a repeated Chatham hour the original returned 13:15 UTC. The fix returned 14:15 UTC, agreeing with independent minute enumeration. A single unchanged Go service file and a pinned cron dependency were extracted. No full server was built. Multica publishes source under [additional license conditions](https://github.com/multica-ai/multica/blob/main/LICENSE).
- [LangBot 3862](https://github.com/langbot-app/LangBot/pull/3862). A repeat of the public form check returned one option before and three after. The [prior comparison](measurements.md) contains the separate pytest and direct-call baselines.

## Reproduction

Use the examples' `sources.json` files and [prepare](prepare.md) on local public clones containing all referenced objects. Choose a new pair directory. For the calendar experiment supply the dependency via `--dep cronlib=/absolute/path/to/cron`. Set a writable, absolute GOCACHE on the Go examples. Supply the Python dependencies indicated in each README.

```sh
python3 -B -m runtwice.prepare examples/backoff --repo "$REPO" --out "$PAIR"
python3 -B -m runtwice verify examples/backoff --pair "$PAIR" --json
python3 -B examples/backoff/compare_clocks.py --before "$PAIR/before" --after "$PAIR/after"
```

See [timing samples, identity digests and target observations](round3-timings.json). The prebuilt clock numbers measure five parallel paired invocations on the same binaries as the wall baseline, with build costs excluded. The first and second elements of each pair refer to original and candidate. The cron raw vectors hold planned time, removal time, observed time and lateness in seconds. Snapshot identity does not cover system timezone data or the compiler itself.
