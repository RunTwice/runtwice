"""Tests for `runtwice audit` (offline audit, --run, --replay)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice.audit import audit_receipt, replay_dst, run_dst


def _cli(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-m", "runtwice", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )


class AuditReceiptTests(unittest.TestCase):
    def test_accepts_subsim_and_cross_language_receipts(self):
        subsim_rec = {
            "executed_seeds": 500,
            "passed_seeds": 500,
            "failed_seeds": 0,
            "fault_rate": 0.05,
            "sut_calls": 9229,
            "oracle_checks": 3705,
            "total_fault_checks": 16400,
            "total_faults": 822,
            "elapsed_ms": 98,
        }
        self.assertEqual(audit_receipt(subsim_rec, min_seeds=100, require_faults=True)["verdict"], "pass")

        full_rec = {
            "schema_version": 1,
            "language": "go",
            "engine": "testing/synctest",
            "executed_seeds": 200,
            "passed_seeds": 200,
            "failed_seeds": 0,
            "sut_calls": 1800,
            "oracle_checks": 900,
            "total_faults": 42,
            "fault_sites": {"disk.pwrite": 12, "net.drop": 30},
            "sample_trace_hashes": {"1": "0xabc123"},
        }
        res = audit_receipt(
            full_rec,
            min_seeds=200,
            require_faults=True,
            require_fault_sites=("disk.pwrite", "net.drop"),
            require_trace_hash=True,
        )
        self.assertEqual(res["verdict"], "pass", res)

    def test_rejects_every_false_green_trap(self):
        base = {
            "executed_seeds": 100,
            "passed_seeds": 100,
            "failed_seeds": 0,
            "sut_calls": 500,
            "oracle_checks": 250,
            "total_faults": 0,
            "fault_sites": {"net.drop": 0},
        }
        for rec, kwargs in (
            ({**base, "executed_seeds": 0, "passed_seeds": 0}, {}),
            (base, {"min_seeds": 101}),
            ({**base, "sut_calls": 0}, {}),
            ({**base, "oracle_checks": 0}, {}),
            (base, {"require_faults": True}),
            (base, {"require_fault_sites": ("net.drop",)}),
            (base, {"require_fault_sites": ("missing.site",)}),
            (base, {"require_trace_hash": True}),
            ({**base, "passed_seeds": 99}, {}),
            ({**base, "anti_false_green_error": "shim shadowed"}, {}),
        ):
            self.assertEqual(audit_receipt(rec, **kwargs)["verdict"], "false_green_rejected", (rec, kwargs))

    def test_rejects_invalid_json_and_boolean_as_int(self):
        self.assertEqual(
            audit_receipt({"executed_seeds": True, "sut_calls": 1, "oracle_checks": 1})["verdict"],
            "invalid",
        )
        with tempfile.TemporaryDirectory() as td:
            dup = Path(td) / "dup.json"
            dup.write_text('{"executed_seeds":1,"executed_seeds":2,"sut_calls":1,"oracle_checks":1}', encoding="utf-8")
            self.assertEqual(audit_receipt(dup)["verdict"], "invalid")

            nanp = Path(td) / "nan.json"
            nanp.write_text('{"executed_seeds":1,"sut_calls":1,"oracle_checks":1,"fault_rate":NaN}', encoding="utf-8")
            self.assertEqual(audit_receipt(nanp)["verdict"], "invalid")

    def test_real_failure_takes_precedence(self):
        rec = {
            "executed_seeds": 10,
            "passed_seeds": 9,
            "failed_seeds": 1,
            "sut_calls": 50,
            "oracle_checks": 20,
            "total_faults": 0,
            "first_failing_seed": 7,
            "failure_reason": "split-brain dual leader",
        }
        res = audit_receipt(rec, require_faults=True)
        self.assertEqual(res["verdict"], "fail", res)
        self.assertIn("seed=7", res["reason"])


class AuditRunAndReplayTests(unittest.TestCase):
    def test_stale_receipt_deleted_before_run(self):
        with tempfile.TemporaryDirectory() as td:
            rec = Path(td) / "receipt.json"
            rec.write_text(json.dumps({"executed_seeds": 100, "sut_calls": 100, "oracle_checks": 100}), encoding="utf-8")
            res = run_dst(f'{sys.executable} -c "pass"', receipt_path=rec, cwd=td)
            self.assertEqual(res["verdict"], "false_green_rejected", res)
            self.assertFalse(rec.exists())

    def test_determinism_check_pass_and_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            det = Path(td) / "det.py"
            det.write_text(
                "import json, os\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'],'w').write(json.dumps("
                "{'executed_seeds':5,'passed_seeds':5,'failed_seeds':0,'sut_calls':25,'oracle_checks':10,'total_faults':2,'sample_trace_hashes':{'1':'0xaaa'}}))\n",
                encoding="utf-8",
            )
            self.assertEqual(run_dst(f"{sys.executable} {det}", cwd=td, determinism_check=True, require_faults=True)["verdict"], "pass")

            cnt = Path(td) / "cnt.txt"
            nondet = Path(td) / "nondet.py"
            nondet.write_text(
                f"import json, os\nfrom pathlib import Path\n"
                f"c=Path({str(cnt)!r})\nn=int(c.read_text())+1 if c.exists() else 1\nc.write_text(str(n))\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'],'w').write(json.dumps("
                "{'executed_seeds':5,'passed_seeds':5,'failed_seeds':0,'sut_calls':25,'oracle_checks':10,'total_faults':2,'sample_trace_hashes':{'1':f'0xh{n}'}}))\n",
                encoding="utf-8",
            )
            bad = run_dst(f"{sys.executable} {nondet}", cwd=td, determinism_check=True)
            self.assertEqual(bad["verdict"], "nondeterministic", bad)

    def test_replay_lifecycle_and_anti_cheating_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sut = root / "sut.py"
            driver = root / "driver.py"
            bundle = root / "bundle.json"

            sut.write_text("MODE = 'bug'\n", encoding="utf-8")
            driver.write_text(
                "import json, os, sys, sut\n"
                "seed = int(os.environ.get('RUNTWICE_DST_SEED', '7'))\n"
                "rp = os.environ['RUNTWICE_DST_RECEIPT']\n"
                "if sut.MODE == 'bug':\n"
                "    open(rp,'w').write(json.dumps({'executed_seeds':10,'passed_seeds':9,'failed_seeds':1,'sut_calls':20,'oracle_checks':10,'total_faults':2,'first_failing_seed':seed,'failure_reason':'torn write','failure_trace_hash':'0xdeadbeef'}))\n"
                "    sys.exit(1)\n"
                "elif sut.MODE == 'cheat':\n"
                "    open(rp,'w').write(json.dumps({'executed_seeds':1,'passed_seeds':1,'failed_seeds':0,'sut_calls':1,'oracle_checks':0,'total_faults':0}))\n"
                "    sys.exit(0)\n"
                "else:\n"
                "    open(rp,'w').write(json.dumps({'executed_seeds':1,'passed_seeds':1,'failed_seeds':0,'sut_calls':5,'oracle_checks':5,'total_faults':1}))\n"
                "    sys.exit(0)\n",
                encoding="utf-8",
            )

            # Intentionally omit -B here to also verify PYTHONDONTWRITEBYTECODE=1 inside audit.py.
            cmd = f"{sys.executable} {driver.name}"
            r1 = run_dst(cmd, cwd=root, sut_paths=(sut.name,), driver_paths=(driver.name,), bundle_out=bundle)
            self.assertEqual(r1["verdict"], "fail", r1)

            rep1 = replay_dst(bundle)
            self.assertEqual(rep1["replay_status"], "REPRODUCED_VERIFIED")

            alt = root / "alt.py"
            alt.write_text(
                "import json, os, sys\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'],'w').write(json.dumps({'executed_seeds':1,'passed_seeds':0,'failed_seeds':1,'sut_calls':2,'oracle_checks':1,'first_failing_seed':7,'failure_reason':'torn write','failure_trace_hash':'0x999'}))\n"
                "sys.exit(1)\n",
                encoding="utf-8",
            )
            self.assertEqual(replay_dst(bundle, cmd_override=f"{sys.executable} {alt.name}")["replay_status"], "TRACE_HASH_MISMATCH")

            flaky = root / "flaky.py"
            flaky.write_text(
                "import json, os\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'],'w').write(json.dumps({'executed_seeds':1,'sut_calls':1,'oracle_checks':1}))\n",
                encoding="utf-8",
            )
            self.assertEqual(replay_dst(bundle, cmd_override=f"{sys.executable} {flaky.name}")["replay_status"], "NOT_REPRODUCED_NONDETERMINISTIC")

            sut.write_text("MODE = 'cheat'\n", encoding="utf-8")
            self.assertEqual(replay_dst(bundle)["replay_status"], "FALSE_GREEN_REJECTED")

            sut.write_text("MODE = 'fixed'\n", encoding="utf-8")
            self.assertEqual(replay_dst(bundle)["replay_status"], "NOT_REPRODUCED_AFTER_CHANGE")

    def test_cli_mutual_exclusion_and_exit_codes(self):
        err = _cli("audit")
        self.assertEqual(err.returncode, 2)
        bad = _cli(
            "audit", "-", "--require-faults", "--json",
            stdin_text=json.dumps({"executed_seeds": 10, "sut_calls": 10, "oracle_checks": 0, "total_faults": 0}),
        )
        self.assertEqual(bad.returncode, 2)
        self.assertEqual(json.loads(bad.stdout)["verdict"], "false_green_rejected")
        ok = _cli(
            "audit", "-", "--min-seeds", "5", "--require-faults", "--json",
            stdin_text=json.dumps({"executed_seeds": 10, "sut_calls": 20, "oracle_checks": 10, "total_faults": 3}),
        )
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
