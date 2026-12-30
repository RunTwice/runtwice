"""RunTwice CLI: map, patches, audit."""

from __future__ import annotations

import argparse
import json

from . import __version__


def _exit_for_verdict(verdict: str) -> int:
    return {
        "pass": 0,
        "reproduced": 0,
        "reproduced_drifted": 0,
        "fixed": 0,
        "fail": 1,
        "nondeterministic": 1,
        "false_green_rejected": 2,
        "inconclusive": 2,
        "invalid": 2,
    }.get(verdict, 2)


def _print_map(data: dict) -> None:
    from .guidance import TOPIC_ALIASES
    print("Start from what you notice in the system")
    print("  Slow feedback or deciding what to test next                 runtwice map compose")
    print("  Write feeds cache, index, or worker (downstream consumer)   runtwice map invariants")
    print("  Stateful lifecycle or many input combinations               runtwice map property")
    print("  Equivalent paths, warm/fresh readers, or metamorphic checks runtwice map differential")
    print("  Concurrent edits, async callbacks, or operation histories   runtwice map concurrency")
    print("  Retries, expiry, virtual time, or crash recovery            runtwice map dst")
    print("  Small, explicit state space to exhaust                      runtwice map formal")
    print("  Passing tests missed a real bug                             runtwice map mutation")
    print("  Latency or work grows with data scale                       runtwice map perf")
    aliases_s = ", ".join(TOPIC_ALIASES)
    print(f"\nShortcut aliases: {aliases_s} (e.g. `runtwice map stateful`)")
    print("\nAll method cards (run `runtwice map <topic>` for one card)\n")
    for row in data["topics"]:
        cues_s = ", ".join(row["discovery_cues"])
        print(f"- {row['id']:12s} [{row['tier']:7s}|{row['status']:6s}] {row['title']}")
        print(f"  When:     {row['situation']}")
        print(f"  Discover: {cues_s}")


def _print_patches(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    for err in report.get("errors", []):
        print(f"  [invalid      ] {err.get('id', '?')} ({err.get('reason')}): {err.get('message')}")
        for cand in err.get("candidates", []):
            print(f"    line {cand['line']} ({cand['difference']}): {cand['exact']!r}")
        if err.get("matched_lines"):
            print(f"    matched_lines: {err['matched_lines']}")
    for w in report.get("warnings", []):
        if isinstance(w, dict) and w.get("code") == "high_skip_ratio":
            print(f"  [warning      ] high_skip_ratio: executed={w['executed']} skipped={w['skipped']} ratio={w['ratio']}")
        else:
            print(f"  [warning      ] {w}")
    for r in report.get("results", []):
        desc = f" — {r['description']}" if r.get("description") else ""
        detail = (
            f" | {r['detail']}"
            if r.get("detail") and r["outcome"] in ("killed", "compile_error", "timeout", "unattributed", "inconclusive")
            else ""
        )
        print(f"  [{r['outcome']:13s}] {r['id']} ({r['file']}, {r['seconds']}s){desc}{detail}")
    if report.get("untested_ids"):
        print("  untested: " + ", ".join(report["untested_ids"]))


def _print_audit(report: dict, mode: str) -> None:
    if mode == "replay":
        status = report.get("replay_status") or report["verdict"]
        print(f"{report['verdict']} [{status}]: {report['reason']}")
        drifted = report.get("drifted_inputs") or []
        if drifted:
            print(f"drifted_inputs={len(drifted)}")
        return
    print(f"{report['verdict']}: {report['reason']}")
    if report.get("failed_run"):
        print(f"failed_run={report['failed_run']}")
    s = report.get("summary")
    if s:
        print(
            f"seeds={s['executed_seeds']} sut_calls={s['sut_calls']} "
            f"oracle_checks={s['oracle_checks']} faults={s['total_faults']} "
            f"trace_hash={s['has_trace_hash']}"
        )
    if report.get("bundle_path"):
        print(f"bundle: {report['bundle_path']}")
    for err in report.get("gate_errors", []):
        print(f"  - {err}")


def build_parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(
        prog="runtwice",
        description="RunTwice helps developers and coding agents choose focused checks and catch regressions earlier.",
        epilog=(
            "Examples:\n"
            "  runtwice map --install-skill                        # Install the project skill\n"
            "  runtwice map compose                                # Decide which tests to run first\n"
            "  runtwice patches --demo                             # Try the bundled discount example\n"
            "  runtwice map                                        # Browse 16 concise method cards\n"
            "  runtwice map dst                                    # Read one method card on demand\n"
            "  runtwice patches faults.json --test-cmd 'pytest -q' # Check one plausible mistake\n"
            "  runtwice audit receipt.json --require-faults        # Reject false-green DST receipts\n\n"
            "Exit codes:\n"
            "  0  pass / reproduced / reproduced_drifted / fixed\n"
            "  1  fail / nondeterministic\n"
            "  2  false_green_rejected / inconclusive / invalid"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    root.add_argument("-V", "--version", action="version", version=f"runtwice {__version__}")
    sub = root.add_subparsers(dest="command", required=True)

    # 1. map
    map_p = sub.add_parser(
        "map",
        help="browse 16 concise verification method cards, read one on demand, or install SKILL.md",
        allow_abbrev=False,
    )
    map_p.add_argument("topic", nargs="?", help="playbook topic id (omit to list the matrix)")
    map_p.add_argument("--all", action="store_true", help="print all 16 playbooks")
    map_p.add_argument("--install-skill", action="store_true", help="install the thin SKILL.md for a coding agent client")
    map_p.add_argument("--client", default="project", choices=("project", "codex", "claude", "gemini"))
    map_p.add_argument("--target-dir", help="custom directory for --install-skill")
    map_p.add_argument("--cwd", default=".", help="project directory for --client project")
    map_p.add_argument("--dry-run", action="store_true", help="preview --install-skill without writing")
    map_p.add_argument("--check", action="store_true", help="check whether installed SKILL.md is up to date")
    map_p.add_argument("--json", action="store_true")

    # 2. patches
    pat_p = sub.add_parser(
        "patches",
        help="inject semantic fault patches in an isolated CoW/copy sandbox (any language)",
        epilog=(
            "Input JSON schema (array or {\"patches\": [...]}):\n"
            '  [{"id":"drop-guard","file":"path/to/file.go","description":"optional",'
            '"find":"exact unique snippet","replace":"mutated snippet"}]\n'
            "Run with --demo for a self-contained example. A survivor means fail.\n"
            "A compile_error, timeout, untested patch or unattributed exit alone means inconclusive.\n"
            "Sandbox clones source/test files via CoW reflink or copy (never hardlinks), excludes .git/target/build/dist,\n"
            "and symlinks node_modules/.venv/venv. Sets RUNTWICE_CACHE_DIR and RUNTWICE_TEST_SUMMARY per invocation.\n"
            "Use --test-report go-json|vitest-json|summary with --require-execution to catch 0-test or skipped runs.\n"
            "For pnpm/yarn/npm workspaces, pass the monorepo root as --root and filter the package in --test-cmd."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    pat_p.add_argument("source", nargs="?", metavar="FILE_OR_DASH", help="JSON patch list file or - for stdin")
    pat_p.add_argument("--demo", action="store_true", help="try two example tests in a temporary project")
    pat_p.add_argument("--root", default=".", help="workspace root to clone via CoW reflink or copy")
    pat_p.add_argument("--build-cmd", help="optional build/typecheck command run before --test-cmd")
    pat_p.add_argument("--test-cmd", default="", help="shell command that exits 0 on pass (optional with --check)")
    pat_p.add_argument("--budget", type=float, default=60.0, help="seconds before stopping new patches (default 60)")
    pat_p.add_argument("--timeout", type=float, default=None, help="per-patch timeout in seconds (default: auto min(15s, max(2s, 4x baseline)))")
    pat_p.add_argument("--check", action="store_true", help="batch-validate all patches without running tests")
    pat_p.add_argument("--test-report", choices=("go-json", "vitest-json", "summary"), default=None, help="structured test report format for 0-test/SKIP detection")
    pat_p.add_argument("--require-execution", action="store_true", help="require observed executed test count > 0 on baseline and every mutant")
    pat_p.add_argument("--min-executed", type=int, default=None, help="minimum executed test count (implies --require-execution)")
    pat_p.add_argument("--require-test", action="append", default=[], dest="require_tests", help="require matching test name to execute (repeatable; implies --require-execution)")
    pat_p.add_argument("--cargo-cache", choices=("none", "run"), default="none", help="use a per-run exclusive CARGO_TARGET_DIR inside RUNTWICE_CACHE_DIR")
    pat_p.add_argument("--json", action="store_true")

    # 3. audit
    aud_p = sub.add_parser(
        "audit",
        help="audit DST/test receipts against false greens, or run/replay with SHA-256 sealing",
        epilog=(
            "Language-agnostic receipt JSON schema:\n"
            '  {"executed_seeds": 200, "passed_seeds": 200, "failed_seeds": 0,\n'
            '   "sut_calls": 1800, "oracle_checks": 900, "total_faults": 42,\n'
            '   "fault_sites": {"disk.pwrite": 12}, "sample_trace_hashes": {"1": "0xabc"}}\n'
            "Modes (choose exactly one): positional FILE_OR_DASH | --run <CMD> | --replay <BUNDLE>"
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    aud_p.add_argument("source", nargs="?", metavar="FILE_OR_DASH", help="receipt JSON file or - for stdin")
    aud_p.add_argument("--run", dest="run_cmd", help="execute any language's DST command (supports {receipt} and sets RUNTWICE_DST_RECEIPT) and audit its receipt")
    aud_p.add_argument("--replay", dest="replay_bundle", help="verify SHA-256 digests and replay a failure bundle")
    aud_p.add_argument("--cmd", dest="cmd_override", help="override replay command template (with --replay)")
    aud_p.add_argument("--replay-cmd", help="optional replay template supporting {seed} and {receipt} (with --run)")
    aud_p.add_argument("--receipt", help="receipt path for --run (defaults to a fresh temp path)")
    aud_p.add_argument("--cwd", default=None, help="working directory for --run or --replay")
    aud_p.add_argument("--sut", action="append", default=[], help="SUT file/dir to SHA-256 seal (with --run)")
    aud_p.add_argument("--driver", action="append", default=[], help="driver file/dir to SHA-256 seal (with --run)")
    aud_p.add_argument("--min-seeds", type=int, help="minimum executed seeds (default 1)")
    aud_p.add_argument("--require-faults", action="store_true")
    aud_p.add_argument("--require-fault-site", action="append", default=[], dest="require_fault_sites")
    aud_p.add_argument("--require-trace-hash", action="store_true")
    aud_p.add_argument("--determinism-check", action="store_true", help="audit both runs, then compare trace hashes (with --run)")
    aud_p.add_argument("--bundle-out", help="write SHA-256-sealed failure_bundle.json on failure (with --run)")
    aud_p.add_argument("--timeout", type=float, default=120.0)
    aud_p.add_argument("--json", action="store_true")

    return root


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "map":
        if args.install_skill or args.check:
            from .install import setup_skill
            try:
                report = setup_skill(
                    client=args.client,
                    target_dir=args.target_dir,
                    cwd=args.cwd,
                    dry_run=args.dry_run,
                    check_only=args.check,
                )
            except (OSError, ValueError) as exc:
                print(json.dumps({"verdict": "invalid", "reason": str(exc)}) if args.json else f"invalid: {exc}")
                return 2
            print(json.dumps(report) if args.json else f"{report['action']}: {report['destination']}")
            if args.check:
                return 0 if report.get("up_to_date") else 1
            return 0

        from .guidance import TOPICS, get_topic, list_topics
        if args.all:
            cards = [get_topic(item["id"]) for item in TOPICS]
            if args.json:
                print(json.dumps({"playbooks": cards}))
            else:
                for card in cards:
                    print(card["content"].rstrip())
                    print("\n---\n")
            return 0
        if not args.topic:
            data = list_topics()
            print(json.dumps(data)) if args.json else _print_map(data)
            return 0
        try:
            card = get_topic(args.topic)
        except KeyError as exc:
            msg = exc.args[0]
            print(json.dumps({"verdict": "invalid", "reason": msg}) if args.json else f"invalid: {msg}")
            return 2
        if args.json:
            print(json.dumps(card))
        else:
            if card.get("resolved_from"):
                print(f"Focus ({card['resolved_from']} -> {card['id']}): {card['focus']}\n")
            print(card["content"].rstrip())
        return 0

    if args.command == "patches":
        if args.demo:
            if (
                args.source
                or args.check
                or args.root != "."
                or args.test_cmd
                or args.build_cmd
                or args.budget != 60
                or args.timeout is not None
                or args.test_report is not None
                or args.require_execution
                or args.min_executed is not None
                or args.require_tests
                or args.cargo_cache != "none"
            ):
                parser.error("patches --demo accepts only --json")
            from .demo import run_demo
            report = run_demo()
            if args.json:
                print(json.dumps(report))
            else:
                print("Demo only: change the discount threshold from >= 100 to > 100.")
                for name in ("weak", "strong"):
                    trial = report[name]
                    print(f"{name}: {trial['verdict']} (survived: {trial.get('survived', 0)}, killed: {trial.get('killed', 0)})")
                    if trial["verdict"] in ("invalid", "inconclusive"):
                        print(trial["reason"])
                print(report["reason"])
            return _exit_for_verdict(report["verdict"])
        if not args.source:
            parser.error("patches requires a JSON file, - for stdin, or --demo")
        from .patches import run_semantic_patches
        report = run_semantic_patches(
            args.root,
            args.source,
            args.test_cmd,
            build_cmd=args.build_cmd,
            budget_s=args.budget,
            per_test_timeout_s=args.timeout,
            check_only=args.check,
            test_report=args.test_report,
            require_execution=args.require_execution,
            min_executed=args.min_executed,
            require_tests=args.require_tests,
            cargo_cache=args.cargo_cache,
        )
        print(json.dumps(report)) if args.json else _print_patches(report)
        return _exit_for_verdict(report["verdict"])

    if args.command == "audit":
        modes = sum(bool(x) for x in (args.source, args.run_cmd, args.replay_bundle))
        if modes != 1:
            parser.error("audit requires exactly one of: FILE_OR_DASH, --run <CMD>, or --replay <BUNDLE>")
        if args.determinism_check and not args.run_cmd:
            parser.error("--determinism-check requires --run")
        if args.replay_bundle and (args.require_trace_hash or args.require_faults or args.require_fault_sites or args.min_seeds is not None):
            parser.error("--replay uses the saved bundle's requirements. Audit a receipt separately for additional checks.")
        if not args.run_cmd and (args.receipt or args.driver or args.sut or args.bundle_out or args.replay_cmd):
            parser.error("--receipt, --driver, --sut, --bundle-out and --replay-cmd require --run")
        if args.cmd_override and not args.replay_bundle:
            parser.error("--cmd requires --replay")
        from .audit import audit_receipt, replay_dst, run_dst
        if args.run_cmd:
            report = run_dst(
                args.run_cmd,
                receipt_path=args.receipt,
                cwd=args.cwd or ".",
                sut_paths=args.sut,
                driver_paths=args.driver,
                min_seeds=1 if args.min_seeds is None else args.min_seeds,
                require_faults=args.require_faults,
                require_fault_sites=args.require_fault_sites,
                require_trace_hash=args.require_trace_hash,
                determinism_check=args.determinism_check,
                bundle_out=args.bundle_out,
                replay_cmd=args.replay_cmd,
                timeout_s=args.timeout,
            )
            mode = "run"
        elif args.replay_bundle:
            report = replay_dst(
                args.replay_bundle,
                cmd_override=args.cmd_override,
                cwd_override=args.cwd,
                timeout_s=args.timeout,
            )
            mode = "replay"
        else:
            report = audit_receipt(
                args.source,
                min_seeds=1 if args.min_seeds is None else args.min_seeds,
                require_faults=args.require_faults,
                require_fault_sites=args.require_fault_sites,
                require_trace_hash=args.require_trace_hash,
            )
            mode = "audit"
        print(json.dumps(report)) if args.json else _print_audit(report, mode)
        return _exit_for_verdict(report["verdict"])

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
