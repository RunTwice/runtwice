# Paired verification measurements

These measurements cover the time to repeat a prepared experiment, including process startup, verification and any temporary compilation. They exclude checkout, dependency installation, writing the driver and defining the expectation. The machine was running Linux x86-64. Compare methods on the same rows. There is no estimate of full release-cycle savings.

## Public workflow form parser

[LangBot change 3862](https://github.com/langbot-app/LangBot/pull/3862) changed how a select field handles a full-width comma. The exact Git exports from `a5a05497` and `69e09954` returned one unsplit option and three options respectively. Both revisions split ASCII commas. A deliberate miss returned the right options without exercising the full-width separator. No UI was run.

Both sides used the same SDK sources, unchanged across these revisions. The [example and benchmark](../examples/langbot/README.md) document how to prepare the two small subject trees. The test environment used Python 3.12.13 and pytest 9.0.3. Each method executed three probes on each side. One warm-up per method preceded seven measured runs in rotating order.

| Method | Median seconds for both revisions |
| --- | ---: |
| Two focused pytest processes, no plugin autoload | 1.20691 |
| Same driver invoked twice with dedicated assertions | 0.44668 |
| RunTwice CLI including both driver calls | 0.50331 |

RunTwice took 58.3% less wall time than the pytest pair. The simpler direct driver was faster still. RunTwice added 0.057 seconds to that path for startup, source checks and paired validation. The benefit here depends heavily on how the original checks are launched. This result does not predict speedups in an existing warm test process.

## Synthetic C++ timer

The original prototype built its temporary executable for each of six probes. The current driver builds once per revision, then replays three timelines in separate processes. Both checked a stale callback, normal expiry and omitted callback. The previous prototype used compile-time selection and this prototype uses separate source directories. This compares two end-to-end implementations rather than isolating a single compiler flag.

Five alternating paired wall-time samples after one warm-up, Python 3.10.12 and g++ 11.2.0, gave medians of 4.0024 seconds for six builds and 1.3724 seconds for two, a 65.7% reduction. Application startup, deployment and network time were outside this test.

## Raw wall times in seconds

```json
{
  "langbot": {
    "pytest_pair": [
      1.20118,
      1.21031,
      1.23684,
      1.22607,
      1.20607,
      1.19901,
      1.20691
    ],
    "direct_pair": [
      0.46395,
      0.48105,
      0.44668,
      0.46063,
      0.44344,
      0.44088,
      0.44521
    ],
    "verify_pair": [
      0.50331,
      0.49745,
      0.50645,
      0.52536,
      0.53608,
      0.49865,
      0.49926
    ]
  },
  "timer": {
    "reference": [
      4.0024,
      4.1539,
      3.9975,
      4.0771,
      3.9964
    ],
    "runtwice": [
      1.3724,
      1.485,
      1.3709,
      1.5246,
      1.3716
    ]
  }
}
```
