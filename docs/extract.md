# Prepare paired local subjects

Run from the RunTwice root with Python 3.10+ and Git supporting
`rev-parse --show-object-format`. Supply a trusted local repository root,
two full hexadecimal commit IDs in its native object format and a new
output directory under an existing parent outside both repositories.
Keep the repository and output parent stationary during extraction.

For example, with these shell variables set and both commits containing
the two selected paths, run

```sh
python3 -B -m runtwice.extract --repo "$repo" \
  --before "$before" --after "$after" --out "$pair" \
  --path src/model.py --path src/helpers
python3 -B -m runtwice verify "$experiment" \
  --before "$pair/before" --after "$pair/after" --json
```

Each `--path` names a literal repository-relative file or directory.
Directories expand recursively. Use UTF-8 paths with forward slashes,
no trailing slash, empty component, control character, backslash, drive
prefix, `.` or `..`. Use `--path=-name` for a leading dash. Selections must
be disjoint, nonempty and yield exactly the same file names on both sides.
Links, submodules, `.git` and [verifier-excluded directories](verify.md)
are rejected. A change in permissions alone yields equal subjects and fails.

The extractor checks both inventories before reading blob contents. Each
subject allows 4,096 files and directories combined and 16 MiB of file
contents. Additional bounds are 4 MiB of Git listing per revision and
256 components and 4,095 UTF-8 bytes per path. Local filesystem and
command-line limits also apply.

The command reads local Git objects without checkout or network transport.
It checks each blob ID and writes raw bytes under `before/` and `after/`,
preserving relative names. It omits permissions, empty directories, filters
and working-tree changes. The sibling `provenance.json` has keys `before`
and `after`. Each contains the full lowercase commit ID in `revision` and
a path-sorted `files` array with `path`, Git object ID `blob` and raw-content
`sha256` per file. This file stays outside the schema 2 subjects and driver
input. It records source identity only. Review dependencies separately.

Success exits 0 after a single directory rename. Handled errors exit 2
with a diagnostic on stderr. Existing destinations are refused, including
dangling links. Ordinary failures clean up temporary output. An abrupt
process termination can leave a temporary sibling. Use a trusted local
Git installation, repository configuration and filesystem with no concurrent
writers. The extractor provides no sandbox or wall-clock deadline.

Run the synthetic tests with `python3 -B -m unittest tests.test_extract -v`.
