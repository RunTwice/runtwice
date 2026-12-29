# Upgrading RunTwice from 0.3 to 0.4

RunTwice still uses Python 3.10+ and its standard library. All three commands remain available.

## Install and refresh the skill

```sh
uv tool install --force git+https://github.com/RunTwice/runtwice.git@v0.4.0
runtwice --version
runtwice map --install-skill --dry-run
```

Check for `runtwice 0.4.0`. Review local edits in `.agents/skills/runtwice/SKILL.md` before replacing it. Then run `runtwice map --install-skill` and `runtwice map --check` from your project root. Use the same `--client` if you installed the skill for a particular client.

## Adapt scripts that read method cards

Both `runtwice map --json` and single-card responses now return `discovery_cues` in place of `recommended_tools`. The entries suggest where to look for suitable tools. For example, use a repository's CI commands to see what it already runs. Never pass a cue directly to a command shell.

To display search hints when reading either version, use a fallback such as `card.get("discovery_cues", card.get("recommended_tools", []))`.

## Check which tests actually ran

The [patch runner](patches.md) now supports `--test-report go-json`, `vitest-json` and `summary`. Configure the project runner to emit that format and require evidence with `--require-execution`. For a targeted check, specify `--require-test NAME`. Inspect the named case and failing assertion before drawing a conclusion.

Source and tests use copy-on-write reflinks or file copies. Linked dependency directories can still point to shared files. On Windows the OS may require permission to create symbolic links. For workspaces, set `--root` to the workspace root and select the affected package in the test command. Set an explicit `--timeout` when the automatic per-patch limit is too short.

A passing `patches --demo` only confirms that the bundled comparison worked. Check the relevant behavior on your own revisions separately.
