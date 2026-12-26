# Migrating from `0.1.x` to `0.2.0`

`v0.2.0` removes historical research layers, tool wrappers, and nested command trees so RunTwice does three things clearly: **`map`**, **`patches`**, **`audit`**. Everything from `0.1.x` remains preserved on the immutable git tag [`v0.1.9`](https://github.com/RunTwice/runtwice/releases/tag/v0.1.9).

| `0.1.x` command | `0.2.0` replacement |
| --- | --- |
| `runtwice guidance [topic]` | `runtwice map [topic]` |
| `runtwice setup ...` | `runtwice map --install-skill ...` |
| `runtwice version` | `runtwice -V` / `runtwice --version` |
| `runtwice run patches ...` | `runtwice patches ...` |
| `runtwice dst audit <file>` | `runtwice audit <file>` |
| `runtwice dst run --cmd ...` | `runtwice audit --run ...` |
| `runtwice dst replay --bundle ...` | `runtwice audit --replay ...` |
| `runtwice run mutate` | Removed (use `runtwice patches` or `mutmut`/`Stryker`/`cargo-mutants`/`gremlins`) |
| `runtwice run go-fuzz` / `hypothesis` | Removed (invoke `go test -fuzz` / `pytest` natively) |
| `runtwice blueprint ...` | Removed (use CI / `Makefile` / agent orchestration natively) |
| `runtwice compare ...` | Removed (use `hyperfine` / `go test -bench` / `pytest-benchmark`; old code in `v0.1.9`) |
| `runtwice check` / `verify` / `prepare` / `extract` | Removed (archived on git tag `v0.1.9`) |
