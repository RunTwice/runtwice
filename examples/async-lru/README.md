# Stale completion after invalidation

This probe covers aio-libs/async-lru PR 797. Use the separately supplied
exports, each containing the pristine `async_lru/__init__.py`.

| Directory | Revision |
| --- | --- |
| before | `f1261c2a8b2617b46e53d9c8a2bdeac4a7b77ec8` |
| after | `87d57a21cbca773b1c9e105a4209082feaaf031f` |

From the repository root, set `LAB` to the parent of those directories and run

```sh
python3.12 -B -m runtwice verify examples/async-lru \
  --before "$LAB/before" --after "$LAB/after" --json
```

The driver loads the named file directly once per subject. Each case uses
a fresh event loop and decorated loader. No installation or build is needed.
For synthetic tests alone, Python 3.10+ suffices without either export.

```sh
python3 -B -m unittest discover -s tests -p test_schedule.py -v
```

Each actual loader invocation returns a value tagged with its call number
unless it raises. The target pauses inside the first load, records successful
public invalidation, and awaits a replacement for the same key. Only then
does it release the first load. The driver records the exception at the
loader and again when the original caller receives it, before rereading.

With no expiry or further invalidation, the replacement should remain cached.
A hit returns `plum-2` in two total calls. Eviction causes a third invocation
during the reread and returns `plum-3`. The normal control reads twice with
one load. The missed probe delivers the failure before starting the
replacement, so two calls look correct even when stale eviction is possible.
Its required order must remain uncovered.

`Schedule` gates cooperating tasks in declaration order. A controller waits
for an arrival and explicitly releases it. Await the worker inside its
context to receive its result or exception. Early exit cancels and drains
the task. One-second waits guard against stalls and assume cancellation
cooperation. Only observed checkpoints enter the trace.

This checks one key and one failure ordering. It does not exercise TTL,
caller cancellation in the cache, or arbitrary interleavings. The public
reread exposes the effect without inspecting internal callbacks. The
verifier's batch times include interpreter startup and all three probes.
