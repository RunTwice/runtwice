# Prepare a pair from pinned sources

From the RunTwice root, use Python 3.10+ and local Git with
`rev-parse --show-object-format`. Use a reviewed UTF-8 `sources.json` in the
experiment directory. For [Multica](../examples/multica-calendar/README.md)
use the [full pinned selection](../examples/multica-calendar/sources.json).
The small manifest below illustrates extraction only and omits files needed
to compile the cron dependency.

```json
{
  "before": "2f56cf3bb45427d7c2c5d6d4b40a1d1d878066f3",
  "after": "407964d7654a0440831cb4e663dec82dc55d037f",
  "paths": ["server/internal/service/cron.go"],
  "dependencies": {
    "cronlib": {
      "revision": "ccba498c397bb90a9c84945bbb0f7af2d72b6309",
      "paths": ["go.mod", "cron.go"]
    }
  }
}
```

Set `example` to that directory, `multica` and `cron` to trusted local Git
roots and `pair` to a fresh path under an existing directory outside the
repositories. Run

```sh
python3 -B -m runtwice.prepare "$example" --repo "$multica" \
  --out "$pair" --dep "cronlib=$cron"
```

Each subject contains `server/internal/service/cron.go`, `cronlib/go.mod`
and `cronlib/cron.go`. A fixed selection is exported once and copied into
the second subject. Preparation never invokes the example. For an example
with a reviewed schema 2 manifest and driver, run [verification](verify.md)
separately with

```sh
python3 -B -m runtwice verify "$example" \
  --pair "$pair" --json
```

## Contract and limits

- Use exactly the fields shown. Omit `dependencies` or use `{}` for none.
  Supply exactly one `--dep NAME=LOCAL_GIT_PATH` per name. Duplicate keys,
  URLs and colons in selections are rejected. Names start with an ASCII
  letter, digit or underscore and may also contain dots and hyphens.
  No trailing dot, Windows device name, excluded directory or name over
  255 characters. Names must be distinct from one another and all selected
  top-level paths ignoring case.
- [Extraction rules](extract.md) apply to every repository. Use full commit
  IDs and disjoint literal paths to regular files or directories. The main
  revisions must yield matching file names and different content. Links
  and submodules are rejected. The manifest is limited to 16 MiB. Each
  complete subject including dependency directories allows 4,096 entries
  and 16 MiB of contents. Prefixed paths must still fit the extractor limits.
- `provenance.json` sits next to `before/` and `after/`. Each side records
  the verifier's final tree `sha256`, main `revision` and `files`. When
  present, `dependencies[NAME]` records its own `revision` and `files`.
  Each file has a repository-relative `path`, Git `blob` ID and byte
  `sha256`. Resolve dependency paths under the named subdirectory.
- Keep local repositories, Git configuration and parent directories trusted
  and stationary. There is no sandbox, checkout, fetch or build. A temporary
  sibling holds the export until an exclusive directory rename. Existing
  output is refused. Linux requires libc `renameat2` and filesystem support,
  macOS uses `renamex_np` and Windows uses `rename`. Other platforms fail
  closed. Success exits 0 and handled errors exit 2. An abrupt termination
  can leave temporary files.

## Checks

`python3 -B -m unittest tests.test_prepare -v` passed seven synthetic tests
on Linux. A temporary smoke run against the two local clones using the
manifest above took 0.115 seconds including Python startup and export.
All six file hashes and Git blob IDs matched the exported bytes. The two
dependency files were byte-identical across subjects. Recomputing the tree
identities gave

| Subject | SHA-256 |
| --- | --- |
| before | `80c9f57050ea6f19be4af6cedb12f7973c91f90ce754916187c3fccb04aa0c99` |
| after | `4302a34d44b662c8b885349661ee2fa653d5d5a81b6c29f6bbfcafc42cb06393` |

Repeating the command against that destination exited 2 and left provenance
unchanged. The smoke run covered preparation only. It did not compile code,
run a driver or measure experiment speedup.
