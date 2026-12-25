# LangBot workflow select options

[LangBot PR 3862](https://github.com/langbot-app/LangBot/pull/3862) concerns
full-width commas in choice fields. Supply two trusted local subject directories
with pristine `src/langbot/pkg/workflow/interaction.py` files.

- `BEFORE` points to baseline `a5a05497e77b8b5a8e582753c2748e5c893ba314`.
- `AFTER` points to candidate `69e0995464e01f00fd85b54422235614bfb41b13`.

Use absolute paths. From the repository root, use Python 3.12 with LangBot's
required dependencies available and the public SDK and compatible source base
on `PYTHONPATH`. Both commands must inherit the same environment. The verifier
requires RunTwice schema 2. The standalone comparison also requires pytest.

```sh
python3.12 -B -m runtwice verify examples/langbot --before "$BEFORE" --after "$AFTER" --json
SUBJECT_ROOT="$BEFORE" python3.12 -B -m pytest -p no:cacheprovider -q -rs examples/langbot/reference_test.py
SUBJECT_ROOT="$AFTER" python3.12 -B -m pytest -p no:cacheprovider -q -rs examples/langbot/reference_test.py
```

Run each pytest command separately so an expected baseline failure doesn't
stop the candidate run. The target expects three ordered label/value pairs
from `red，green，blue`. Only a single unsplit pair matches the declared regression.
Check the baseline failure against that specific result. The ASCII control
expects three pairs on both sides. The missed probe checks the same ASCII
result and then skips because the target requires U+FF0C. With the stated
behavior, pytest should report one failure, one pass and one skip before,
then two passes and one skip after.

The module loads once per subject. Each call receives fresh field data.
Events establish the separator supplied and completion of the public call.
They cannot establish internal parser behavior or UI rendering. A separate
UI check would confirm that each color is selectable in a workflow form.

Run only the synthetic wiring checks with Python 3.10+ and the standard library.

```sh
python3 -B -m unittest -v tests.test_form_experiment
```

These checks provide no upstream results or timing measurements.

## Prepare small local subjects

Use a trusted public LangBot checkout that contains both revisions. The
experiment scans only the exported module, and uses one shared SDK version.
The full checkout exceeds the small-subject size budget. Set `LANGBOT` to
the absolute path of the clean candidate checkout, activate the prepared
Python 3.12 environment and run the following from the RunTwice root.

```sh
set -eu
base=a5a05497e77b8b5a8e582753c2748e5c893ba314
head=69e0995464e01f00fd85b54422235614bfb41b13
test "$(git -C "$LANGBOT" rev-parse HEAD)" = "$head"
git -C "$LANGBOT" diff --exit-code "$base" "$head" -- sdk/
work=$(mktemp -d)
export BEFORE="$work/before" AFTER="$work/after"
file=src/langbot/pkg/workflow/interaction.py
mkdir -p "$BEFORE/$(dirname "$file")" "$AFTER/$(dirname "$file")"
git -C "$LANGBOT" show "$base:$file" > "$BEFORE/$file"
git -C "$LANGBOT" show "$head:$file" > "$AFTER/$file"
export PYTHONPATH="$LANGBOT/src:$LANGBOT/sdk/src"
export PYTHONDONTWRITEBYTECODE=1
```

## Compare feedback time

With the same environment as above, run the following from the project root.

```sh
python3.12 -B examples/langbot/benchmark.py --before "$BEFORE" --after "$AFTER" --rounds 7
```

Each sample checks both subjects with three inputs each. The script warms each method once, rotates the order and reports every wall time and the median. The reference starts two focused pytest processes with plugin autoload and the cache provider disabled. The direct path calls the same Python driver twice with simple, case-specific checks. RunTwice launches its CLI and both drivers, checks ordering and exact failure, and fingerprints inputs. No path includes checkout, dependency installation or writing the experiment. Use small trusted snapshots with the same interpreter and dependencies. Rerun locally before drawing conclusions about another application.
