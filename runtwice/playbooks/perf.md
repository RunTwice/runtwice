# 8. Adversarial Performance-Cliff & Work Amplification

**Trigger**
- Hot paths, query/index planners, loops, caches, hash/sort logic, or unbounded fan-out where uniform microbenchmarks look fine yet skewed inputs trigger severe blowups.

**Minimal real experiment**
- Synthesize pathological valid inputs from source assumptions (hot-key skew, collisions, worst-case ordering, deep nesting, N+1 shapes) and run warmed, interleaved before-vs-after measurements.

**Independent oracle**
- Pair wall-clock timings with deterministic work counters (items/rows scanned, SQL/RPC calls, allocations, bytes written); work amplification does not flake on noisy hosts.

**False-green & false-positive pitfalls**
- When latency confidence intervals overlap the allowed regression budget, report `inconclusive`—never "no regression".
- Tiny toy inputs hide quadratic or N+1 scaling cliffs.

**Ecosystem discovery**
- Use the language built-in benchmark runner and existing repo perf suites first. Otherwise search for `statistical benchmarking <lang>` or `profiling / allocation counter <lang>`.
