# 8. Adversarial Performance-Cliff & Work-Amplification Hunting

**Target blind spot**
- Uniform benchmarks look fast, yet specific skewed inputs trigger 100x slowdowns, quadratic blowups, N+1 query storms, or OOM—or hot-path changes regress latency silently under noisy `time` checks.

**LLM white-box synthesis**
- Read cost/selectivity estimators, loop accumulators, cache eviction policies, and hash/sort assumptions in source code, then synthesize **pathological skewed inputs** (e.g., predicate reordering, worst-case collisions, hot-key skew) specifically designed to break those assumptions.

**First-choice open-source engines & RunTwice comparator**
- CLI / command benchmarking: `hyperfine` (mature OSS) or built-in `python3 -m runtwice compare --before '<cmd>' --after '<cmd>' --rounds 12 --budget-pct 10 --json` (randomized AB/BA interleaving + 95% bootstrap CI).
- Language microbenchmarks: `pytest-benchmark`, Go `testing.B`, Criterion (Rust).

**Deterministic judge & anti-false-green**
- Whenever possible, pair wall-clock timing with **deterministic work counters** (rows/items scanned, SQL/RPC calls issued, bytes allocated)—work amplification (e.g. 300 -> 196,000 items) does not flake on noisy CPUs!
- For latency, if the 95% CI straddles the allowed regression budget, report `inconclusive`, never "no regression".
