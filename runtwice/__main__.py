import argparse
import json

from . import verify


def _exit_for_verdict(verdict: str) -> int:
    return {
        "pass": 0,
        "within_budget": 0,
        "no_violation_found": 0,
        "fail": 1,
        "regression": 1,
        "inconclusive": 2,
        "invalid": 2,
    }.get(verdict, 2)


def _print_doctor(report: dict) -> None:
    proj = report["project"]
    print(f"Project: {proj['root']}")
    print("Languages:", ", ".join(proj["languages"]) or "none detected")
    if proj["openapi_files"]:
        print("OpenAPI:", ", ".join(proj["openapi_files"]))
    if proj["test_dirs"]:
        print("Test dirs:", ", ".join(proj["test_dirs"]))
    if proj.get("local_venvs"):
        print("Local venvs:", ", ".join(proj["local_venvs"]))
    print("\nInstalled local engines:")
    for e in report["engines"]:
        print(f"  {e['id']:18s} [{e['status']:7s}] ({e['topic']}) {e['detail']}")


def _print_guidance_map(data: dict) -> None:
    print("Verification Capability Map (run `python3 -m runtwice guidance <topic>` for one playbook):\n")
    for row in data["topics"]:
        ready = [k for k, v in row["local_engines"].items() if v == "ready"]
        local_s = f"ready: {', '.join(ready)}" if ready else "use OSS / external"
        print(f"- {row['id']:12s} [{row['status']:6s}] {row['title']} ({local_s})")
        print(f"  When: {row['situation']}")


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
        print(f"  [{r['outcome']:8s}] {r['id']} ({r['file']}, {r['seconds']}s){desc}")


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


def main():
    root = argparse.ArgumentParser(prog="python3 -B -m runtwice", allow_abbrev=False)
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

    # doctor
    doctor_p = commands.add_parser(
        "doctor", help="probe local runtimes, venvs, and installed verification engines", allow_abbrev=False,
    )
    doctor_p.add_argument("path", nargs="?", default=".", help="project root directory (default: .)")
    doctor_p.add_argument("--json", action="store_true")

    # guidance
    guidance_p = commands.add_parser(
        "guidance", help="show the verification capability map or one on-demand playbook", allow_abbrev=False,
    )
    guidance_p.add_argument("topic", nargs="?", help="playbook topic id (omit to list the map)")
    guidance_p.add_argument("--all", action="store_true", help="print all playbooks")
    guidance_p.add_argument("--json", action="store_true")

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

    pat_p = run_sub.add_parser("patches", help="cross-language semantic fault sandbox on an isolated hardlink copy", allow_abbrev=False)
    pat_p.add_argument("source", metavar="FILE_OR_DASH", help="JSON patch list file or - for stdin")
    pat_p.add_argument("--root", default=".", help="workspace root to clone via hardlinks")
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

    if args.command == "doctor":
        from .doctor import inspect_environment
        try:
            report = inspect_environment(args.path)
        except ValueError as exc:
            err = {"verdict": "invalid", "reason": str(exc)}
            print(json.dumps(err) if args.json else f"invalid: {exc}")
            return 2
        if args.json:
            print(json.dumps(report))
        else:
            _print_doctor(report)
        return 0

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

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
