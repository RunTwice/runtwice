import argparse
import json

from . import __version__, verify


def _exit_for_verdict(verdict: str) -> int:
    return {
        "pass": 0,
        "within_budget": 0,
        "no_violation_found": 0,
        "reproduced": 0,
        "reproduced_drifted": 0,
        "fixed": 0,
        "fail": 1,
        "regression": 1,
        "nondeterministic": 1,
        "inconclusive": 2,
        "invalid": 2,
        "false_green_rejected": 2,
    }.get(verdict, 2)


def _print_guidance_map(data: dict) -> None:
    print("Verification Matrix (run `python3 -m runtwice guidance <topic>` for one playbook):\n")
    for row in data["topics"]:
        tools_s = ", ".join(row["recommended_tools"])
        print(f"- {row['id']:12s} [{row['tier']:7s}|{row['status']:6s}] {row['title']}")
        print(f"  When: {row['situation']}")
        print(f"  Tools: {tools_s}")


def _print_compare(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    if "summary" in report:
        s = report["summary"]
        print(
            f"median: {s['before_median_ms']:.2f}ms -> {s['after_median_ms']:.2f}ms | "
            f"mean: {s['before_mean_ms']:.2f}ms -> {s['after_mean_ms']:.2f}ms | "
            f"p95: {s['before_p95_ms']:.2f}ms -> {s['after_p95_ms']:.2f}ms"
        )
        print(f"change ({report['metric']}): {report['relative_change_pct']:+.2f}% | ci95: {report['ci95_pct']} | rounds: {report['rounds']}")


def _print_mutate(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    if "tested" in report:
        print(
            f"target={report['target']} candidates={report['candidates']} tested={report['tested']} "
            f"killed={report['killed']} survived={report['survived']} timeout={report['timeout']}"
        )
    for m in report.get("survived_mutants", []):
        print(f"  survived L{m['line']} ({m['kind']} {m['change']}): {m['before']}")


def _print_patches(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    for r in report.get("results", []):
        desc = f" — {r['description']}" if r.get("description") else ""
        detail = f" | {r['detail']}" if r.get("detail") and r["outcome"] in ("killed", "compile_error", "timeout") else ""
        print(f"  [{r['outcome']:13s}] {r['id']} ({r['file']}, {r['seconds']}s){desc}{detail}")


def _print_go_fuzz(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    if report.get("corpus_file"):
        print(f"corpus: {report['corpus_file']}")
    if report.get("failing_input"):
        print(f"input:\n{report['failing_input']}")
    if report.get("replay_command"):
        print(f"replay: {report['replay_command']}")


def _print_hypothesis(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    if report.get("falsifying_example"):
        print(report["falsifying_example"])
    if report.get("reproduce_decorator"):
        print(report["reproduce_decorator"])
    if report.get("install_hint"):
        print(f"hint: {report['install_hint']}")


def _print_blueprint(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    if report.get("project"):
        print(f"project={report['project']} | elapsed={report.get('elapsed_seconds', 0)}s")
    for r in report.get("results", []):
        print(f"  [{r['status']:12s}] {r['id']} ({r['tier']}/{r['topic']}/{r['kind']}, {r['seconds']}s)")
        if r.get("failure_bundle"):
            print(f"      bundle: {r['failure_bundle']}")
        if r["status"] != "pass" and r.get("excerpt"):
            first = r["excerpt"].splitlines()[-1][:140]
            print(f"      -> {first}")


def _print_dst_audit(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    s = report.get("summary")
    if s:
        print(
            f"seeds={s['executed_seeds']} sut_calls={s['sut_calls']} "
            f"oracle_checks={s['oracle_checks']} faults={s['total_faults']} "
            f"trace_hash={s['has_trace_hash']}"
        )
    for err in report.get("gate_errors", []):
        print(f"  - {err}")


def _print_dst_run(report: dict) -> None:
    print(f"{report['verdict']}: {report['reason']}")
    if report.get("bundle_path"):
        print(f"bundle: {report['bundle_path']}")
    for err in report.get("gate_errors", []):
        print(f"  - {err}")


def _print_dst_replay(report: dict) -> None:
    status = report.get("replay_status") or report["verdict"]
    print(f"{report['verdict']} [{status}]: {report['reason']}")
    drifted = report.get("drifted_inputs") or []
    if drifted:
        print(f"drifted_inputs={len(drifted)}")


def main():
    root = argparse.ArgumentParser(prog="python3 -B -m runtwice", allow_abbrev=False)
    root.add_argument("-V", "--version", action="version", version=f"runtwice {__version__}")
    commands = root.add_subparsers(dest="command", required=True)

    # check (existing contract preserved verbatim)
    check_p = commands.add_parser(
        "check", help="judge one recorded observation", allow_abbrev=False,
        description="Check one recorded observation against an independent expectation.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Example (passes with exit code 0)
  echo '{"basis":"Empty queue has size zero","rule":{"kind":"exact","expected":0},"observed":0}' | python3 -m runtwice check - --json

Exit codes are 0 for pass, 1 for fail and 2 for inconclusive or invalid.""",
    )
    check_p.add_argument("source", metavar="FILE_OR_DASH", help="JSON file or - for stdin")
    check_p.add_argument("--json", action="store_true", help="print verdict and reason as JSON")

    # verify (existing contract preserved verbatim)
    verify_p = commands.add_parser(
        "verify", help="compare a paired experiment", allow_abbrev=False,
    )
    verify_p.add_argument("experiment")
    verify_p.add_argument("--pair", help="directory generated by runtwice.prepare")
    verify_p.add_argument("--before")
    verify_p.add_argument("--after")
    verify_p.add_argument("--json", action="store_true")

    # guidance
    guidance_p = commands.add_parser(
        "guidance", help="show the verification capability map or one on-demand playbook", allow_abbrev=False,
    )
    guidance_p.add_argument("topic", nargs="?", help="playbook topic id (omit to list the map)")
    guidance_p.add_argument("--all", action="store_true", help="print all playbooks")
    guidance_p.add_argument("--json", action="store_true")

    # version
    ver_p = commands.add_parser("version", help="print RunTwice version", allow_abbrev=False)
    ver_p.add_argument("--json", action="store_true")

    # setup
    setup_p = commands.add_parser(
        "setup", help="install or check the lightweight RunTwice skill", allow_abbrev=False,
    )
    setup_p.add_argument("--client", default="project", choices=("project", "codex", "claude", "gemini"))
    setup_p.add_argument("--target-dir", help="custom directory to place SKILL.md into")
    setup_p.add_argument("--cwd", default=".", help="working directory for --client project")
    setup_p.add_argument("--dry-run", action="store_true")
    setup_p.add_argument("--check", action="store_true")
    setup_p.add_argument("--json", action="store_true")

    # blueprint {validate, run}
    bp_p = commands.add_parser(
        "blueprint", help="validate or run a cost-tiered project verification blueprint", allow_abbrev=False,
    )
    bp_sub = bp_p.add_subparsers(dest="bp_action", required=True)
    bp_val = bp_sub.add_parser("validate", help="validate a blueprint JSON file", allow_abbrev=False)
    bp_val.add_argument("file", help="path to blueprint JSON")
    bp_val.add_argument("--json", action="store_true")
    bp_run = bp_sub.add_parser("run", help="execute checks in a blueprint JSON file", allow_abbrev=False)
    bp_run.add_argument("file", help="path to blueprint JSON")
    bp_run.add_argument("--workdir", help="override base working directory for relative check cwd")
    bp_run.add_argument("--only", help="run only one check id")
    bp_run.add_argument("--tier", choices=("fast", "gate", "soak"), help="run only checks in one cost tier")
    bp_run.add_argument("--save-failures", dest="save_failures", help="directory to save JSON first-failure bundles")
    bp_run.add_argument("--json", action="store_true")

    # compare
    compare_p = commands.add_parser(
        "compare", help="paired randomized AB/BA latency comparison", allow_abbrev=False,
    )
    compare_p.add_argument("--before", help="before command (or directory when --cmd is set)")
    compare_p.add_argument("--after", help="after command (or directory when --cmd is set)")
    compare_p.add_argument("--pair", help="pair directory containing before/ and after/")
    compare_p.add_argument("--cmd", help="benchmark command to run inside before/ and after/ directories")
    compare_p.add_argument("--cwd", default=".", help="working directory when comparing two commands")
    compare_p.add_argument("--rounds", type=int, default=12)
    compare_p.add_argument("--warmup", type=int, default=2)
    compare_p.add_argument("--budget-pct", type=float, default=10.0)
    compare_p.add_argument("--metric", default="median", choices=("median", "mean", "p95"))
    compare_p.add_argument("--timeout", type=float, default=30.0)
    compare_p.add_argument("--seed", type=int, default=20261225)
    compare_p.add_argument("--json", action="store_true")

    # run {patches, mutate, go-fuzz, hypothesis}
    run_p = commands.add_parser(
        "run", help="run a noise-slicing verification sandbox or bridge", allow_abbrev=False,
    )
    run_sub = run_p.add_subparsers(dest="bridge", required=True)

    pat_epilog = (
        "Input JSON schema (array or object with \"patches\" array):\n"
        '  [{"id":"drop-guard","file":"path/to/file.go","description":"optional",'
        '"find":"exact unique snippet","replace":"mutated snippet"}]\n'
        "  Compile/build failures are reported as outcome=\"compile_error\" (never false \"killed\")."
    )
    pat_p = run_sub.add_parser(
        "patches",
        help="cross-language semantic fault sandbox on an isolated hardlink copy",
        epilog=pat_epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    pat_p.add_argument("source", metavar="FILE_OR_DASH", help="JSON patch list file or - for stdin")
    pat_p.add_argument("--root", default=".", help="workspace root to clone via hardlinks")
    pat_p.add_argument("--build-cmd", help="optional build/typecheck command run before --test-cmd (distinguishes compile_error)")
    pat_p.add_argument("--test-cmd", required=True, help="shell command that exits 0 on pass")
    pat_p.add_argument("--budget", type=float, default=60.0)
    pat_p.add_argument("--timeout", type=float, default=15.0, help="per-patch timeout in seconds")
    pat_p.add_argument("--json", action="store_true")

    mut_p = run_sub.add_parser("mutate", help="targeted Python AST mutation testing on an isolated copy", allow_abbrev=False)
    mut_p.add_argument("--root", default=".", help="workspace root to copy into an isolated temp dir")
    mut_p.add_argument("--target", required=True, help="relative path to Python file inside --root")
    mut_p.add_argument("--lines", help="optional 1-based line or start-end range (e.g. 10-45)")
    mut_p.add_argument("--test-cmd", required=True, help="shell command that exits 0 on pass")
    mut_p.add_argument("--max-mutants", type=int, default=25)
    mut_p.add_argument("--budget", type=float, default=30.0)
    mut_p.add_argument("--timeout", type=float, default=10.0, help="per-mutant timeout in seconds")
    mut_p.add_argument("--json", action="store_true")

    gf_p = run_sub.add_parser("go-fuzz", help="run Go native fuzzing and extract failing corpus", allow_abbrev=False)
    gf_p.add_argument("target", help="Go FuzzXxx function name")
    gf_p.add_argument("--cwd", default=".", help="Go module directory")
    gf_p.add_argument("--package", default=".", help="Go package path")
    gf_p.add_argument("--budget", type=int, default=10, help="fuzztime in seconds")
    gf_p.add_argument("--timeout", type=float, help="hard timeout in seconds")
    gf_p.add_argument("--json", action="store_true")

    hyp_p = run_sub.add_parser("hypothesis", help="run Python Hypothesis tests with counterexample slicing", allow_abbrev=False)
    hyp_p.add_argument("target", help="Python script, test_*.py file, or unittest target name")
    hyp_p.add_argument("--cwd", default=".", help="working directory")
    hyp_p.add_argument("--mode", default="auto", choices=("auto", "script", "unittest"))
    hyp_p.add_argument("--budget", type=float, default=30.0)
    hyp_p.add_argument("--python", dest="python_bin", help="Python interpreter with hypothesis installed")
    hyp_p.add_argument("--uv", action="store_true", help="opt-in to run via `uv run --with hypothesis`")
    hyp_p.add_argument("--json", action="store_true")

    # dst {audit, run, replay}
    dst_epilog = (
        "Unified JSON receipt schema (compatible with subsim and any language DST runner):\n"
        '  {"executed_seeds": 200, "passed_seeds": 200, "failed_seeds": 0,\n'
        '   "sut_calls": 1800, "oracle_checks": 900, "total_faults": 42,\n'
        '   "fault_sites": {"disk.pwrite": 12, "net.drop": 30},\n'
        '   "sample_trace_hashes": {"1": "0xabc..."}, "failure_trace_hash": null}\n'
        "Exit codes: 0=pass/reproduced/fixed, 1=fail/nondeterministic, 2=false_green_rejected/invalid/inconclusive."
    )
    dst_p = commands.add_parser(
        "dst",
        help="cross-language anti-false-green DST receipt audit, runner, and SHA-256 replayer",
        epilog=dst_epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    dst_sub = dst_p.add_subparsers(dest="dst_action", required=True)

    dst_aud = dst_sub.add_parser(
        "audit",
        help="audit one DST receipt JSON (from subsim, Go, Rust, Java, Python, or TS)",
        epilog=dst_epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
        allow_abbrev=False,
    )
    dst_aud.add_argument("source", metavar="FILE_OR_DASH", help="receipt JSON file or - for stdin")
    dst_aud.add_argument("--min-seeds", type=int, default=1)
    dst_aud.add_argument("--require-faults", action="store_true")
    dst_aud.add_argument("--require-fault-site", action="append", default=[], dest="require_fault_sites")
    dst_aud.add_argument("--require-trace-hash", action="store_true")
    dst_aud.add_argument("--json", action="store_true")

    dst_run = dst_sub.add_parser(
        "run",
        help="execute any language's DST command, audit its receipt, and seal failure bundles",
        allow_abbrev=False,
    )
    dst_run.add_argument("--cmd", required=True, help="shell command; supports {receipt} and sets RUNTWICE_DST_RECEIPT")
    dst_run.add_argument("--replay-cmd", help="optional replay template supporting {seed} and {receipt}")
    dst_run.add_argument("--receipt", help="receipt JSON path (defaults to a fresh temp path)")
    dst_run.add_argument("--cwd", default=".", help="working directory for --cmd")
    dst_run.add_argument("--sut", action="append", default=[], help="real SUT file/dir to SHA-256 seal (repeatable)")
    dst_run.add_argument("--driver", action="append", default=[], help="DST driver file/dir to SHA-256 seal (repeatable)")
    dst_run.add_argument("--min-seeds", type=int, default=1)
    dst_run.add_argument("--require-faults", action="store_true")
    dst_run.add_argument("--require-fault-site", action="append", default=[], dest="require_fault_sites")
    dst_run.add_argument("--determinism-check", action="store_true", help="run twice and verify identical trace hashes")
    dst_run.add_argument("--bundle-out", help="path to write SHA-256-sealed failure_bundle.json on failure")
    dst_run.add_argument("--timeout", type=float, default=120.0)
    dst_run.add_argument("--json", action="store_true")

    dst_rep = dst_sub.add_parser(
        "replay",
        help="verify input SHA-256 digests and replay a sealed DST failure bundle",
        allow_abbrev=False,
    )
    dst_rep.add_argument("--bundle", required=True, help="path to failure_bundle.json")
    dst_rep.add_argument("--cmd", dest="cmd_override", help="override replay command template")
    dst_rep.add_argument("--cwd", dest="cwd_override", help="override working directory")
    dst_rep.add_argument("--timeout", type=float, default=120.0)
    dst_rep.add_argument("--json", action="store_true")

    args = root.parse_args()

    if args.command == "check":
        from .check import check
        report = check(args.source)
        print(json.dumps(report) if args.json else f"{report['verdict']}: {report['reason']}")
        return {"pass": 0, "fail": 1, "inconclusive": 2, "invalid": 2}[report["verdict"]]

    if args.command == "verify":
        if args.pair:
            if args.before or args.after:
                verify_p.error("choose --pair or --before and --after")
        elif not args.before or not args.after:
            verify_p.error("provide --pair or both --before and --after")
        report = verify(args.experiment, args.before, args.after, pair=args.pair)
        if args.json:
            print(json.dumps(report))
        else:
            print(report.get("name", args.experiment), "OK" if report["ok"] else "FAILED")
            for key, digest in report.get("sha256", {}).items():
                print(key, digest[:12])
            for side, seconds in report["seconds"].items():
                print(f"{side} {seconds:.3f}s")
                for case, row in report["cases"].items():
                    print(" ", case, json.dumps(row.get(side, "error")))
            for error in report["errors"]:
                print("-", error)
        return 0 if report["ok"] else 1

    if args.command == "guidance":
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
            if args.json:
                print(json.dumps(data))
            else:
                _print_guidance_map(data)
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
            print(card["content"].rstrip())
        return 0

    if args.command == "version":
        print(json.dumps({"version": __version__}) if args.json else f"runtwice {__version__}")
        return 0

    if args.command == "setup":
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
        if args.json:
            print(json.dumps(report))
        else:
            print(f"{report['action']}: {report['destination']}")
        if args.check:
            return 0 if report.get("up_to_date") else 1
        return 0

    if args.command == "blueprint":
        from .blueprint import run_blueprint, validate_blueprint
        if args.bp_action == "validate":
            report = validate_blueprint(args.file)
            if args.json:
                print(json.dumps(report))
            else:
                print(f"{report['verdict']}: {report['reason']}")
            return _exit_for_verdict(report["verdict"])
        report = run_blueprint(
            args.file,
            workdir=args.workdir,
            only=args.only,
            tier=args.tier,
            save_failures_dir=args.save_failures,
        )
        if args.json:
            print(json.dumps(report))
        else:
            _print_blueprint(report)
        return _exit_for_verdict(report["verdict"])

    if args.command == "compare":
        from .compare import compare_commands
        report = compare_commands(
            args.before,
            args.after,
            pair=args.pair,
            cmd=args.cmd,
            cwd=args.cwd,
            rounds=args.rounds,
            warmup=args.warmup,
            budget_pct=args.budget_pct,
            metric=args.metric,
            timeout=args.timeout,
            seed=args.seed,
        )
        if args.json:
            print(json.dumps(report))
        else:
            _print_compare(report)
        return _exit_for_verdict(report["verdict"])

    if args.command == "run":
        if args.bridge == "patches":
            from .mutate import run_semantic_patches
            report = run_semantic_patches(
                args.root,
                args.source,
                args.test_cmd,
                build_cmd=args.build_cmd,
                budget_s=args.budget,
                per_test_timeout_s=args.timeout,
            )
            if args.json:
                print(json.dumps(report))
            else:
                _print_patches(report)
            return _exit_for_verdict(report["verdict"])

        if args.bridge == "mutate":
            from .mutate import run_targeted_mutation
            report = run_targeted_mutation(
                args.root,
                args.target,
                args.test_cmd,
                lines_spec=args.lines,
                max_mutants=args.max_mutants,
                budget_s=args.budget,
                per_test_timeout_s=args.timeout,
            )
            if args.json:
                print(json.dumps(report))
            else:
                _print_mutate(report)
            return _exit_for_verdict(report["verdict"])

        if args.bridge == "go-fuzz":
            from .bridges import run_go_fuzz
            report = run_go_fuzz(
                args.cwd,
                args.target,
                package=args.package,
                budget_s=args.budget,
                timeout_s=args.timeout,
            )
            if args.json:
                print(json.dumps(report))
            else:
                _print_go_fuzz(report)
            return _exit_for_verdict(report["verdict"])

        if args.bridge == "hypothesis":
            from .bridges import run_hypothesis
            report = run_hypothesis(
                args.cwd,
                args.target,
                mode=args.mode,
                budget_s=args.budget,
                python_bin=args.python_bin,
                use_uv=args.uv,
            )
            if args.json:
                print(json.dumps(report))
            else:
                _print_hypothesis(report)
            return _exit_for_verdict(report["verdict"])

    if args.command == "dst":
        from .dst import audit_receipt, replay_dst, run_dst
        if args.dst_action == "audit":
            report = audit_receipt(
                args.source,
                min_seeds=args.min_seeds,
                require_faults=args.require_faults,
                require_fault_sites=args.require_fault_sites,
                require_trace_hash=args.require_trace_hash,
            )
            print(json.dumps(report)) if args.json else _print_dst_audit(report)
            return _exit_for_verdict(report["verdict"])
        if args.dst_action == "run":
            report = run_dst(
                args.cmd,
                receipt_path=args.receipt,
                cwd=args.cwd,
                sut_paths=args.sut,
                driver_paths=args.driver,
                min_seeds=args.min_seeds,
                require_faults=args.require_faults,
                require_fault_sites=args.require_fault_sites,
                determinism_check=args.determinism_check,
                bundle_out=args.bundle_out,
                replay_cmd=args.replay_cmd,
                timeout_s=args.timeout,
            )
            print(json.dumps(report)) if args.json else _print_dst_run(report)
            return _exit_for_verdict(report["verdict"])
        if args.dst_action == "replay":
            report = replay_dst(
                args.bundle,
                cmd_override=args.cmd_override,
                cwd_override=args.cwd_override,
                timeout_s=args.timeout,
            )
            print(json.dumps(report)) if args.json else _print_dst_replay(report)
            return _exit_for_verdict(report["verdict"])

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
