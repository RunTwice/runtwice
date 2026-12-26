"""Tests for the cross-language anti-false-green DST receipt & replay gate."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from runtwice.dst import audit_receipt, replay_dst, run_dst


def _cli(*args: str, stdin_text: str | None = None) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, "-B", "-m", "runtwice", *args],
        input=stdin_text,
        capture_output=True,
        text=True,
        check=False,
    )


class DstAuditTests(unittest.TestCase):
    def test_accepts_subsim_receipt_format_and_cross_language_receipt(self):
        # Exact subsim receipt.json shape (no schema_version / language)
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
        res = audit_receipt(subsim_rec, min_seeds=100, require_faults=True)
        self.assertEqual(res["verdict"], "pass", res)

        # Full cross-language receipt with fault_sites and sample_trace_hashes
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
        res2 = audit_receipt(
            full_rec,
            min_seeds=200,
            require_faults=True,
            require_fault_sites=("disk.pwrite", "net.drop"),
            require_trace_hash=True,
        )
        self.assertEqual(res2["verdict"], "pass", res2)
        self.assertEqual(res2["summary"]["language"], "go")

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
        self.assertEqual(audit_receipt({**base, "executed_seeds": 0, "passed_seeds": 0})["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt(base, min_seeds=101)["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt({**base, "sut_calls": 0})["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt({**base, "oracle_checks": 0})["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt(base, require_faults=True)["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt(base, require_fault_sites=("net.drop",))["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt(base, require_fault_sites=("missing.site",))["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt(base, require_trace_hash=True)["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt({**base, "passed_seeds": 99})["verdict"], "false_green_rejected")
        self.assertEqual(audit_receipt({**base, "anti_false_green_error": "shim shadowed"})["verdict"], "false_green_rejected")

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

    def test_real_failure_verdict_takes_precedence(self):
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


class DstRunAndReplayTests(unittest.TestCase):
    def test_stale_receipt_is_deleted_before_execution(self):
        with tempfile.TemporaryDirectory() as td:
            rec = Path(td) / "receipt.json"
            rec.write_text(json.dumps({
                "executed_seeds": 100, "sut_calls": 100, "oracle_checks": 100, "total_faults": 5
            }), encoding="utf-8")
            # Command exits 0 WITHOUT writing a fresh receipt
            res = run_dst(f'{sys.executable} -c "pass"', receipt_path=rec, cwd=td)
            self.assertEqual(res["verdict"], "false_green_rejected", res)
            self.assertFalse(rec.exists())

    def test_determinism_check_pass_and_mismatch(self):
        with tempfile.TemporaryDirectory() as td:
            counter = Path(td) / "cnt.txt"
            det_script = Path(td) / "det.py"
            det_script.write_text(
                "import json, os\n"
                "r = {'executed_seeds': 5, 'passed_seeds': 5, 'failed_seeds': 0, "
                "'sut_calls': 25, 'oracle_checks': 10, 'total_faults': 2, "
                "'sample_trace_hashes': {'1': '0xaaa', '2': '0xbbb'}}\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'], 'w').write(json.dumps(r))\n",
                encoding="utf-8",
            )
            ok = run_dst(f"{sys.executable} {det_script}", cwd=td, determinism_check=True, require_faults=True)
            self.assertEqual(ok["verdict"], "pass", ok)
            self.assertTrue(ok["determinism_verified"])

            nondet_script = Path(td) / "nondet.py"
            nondet_script.write_text(
                f"import json, os\nfrom pathlib import Path\n"
                f"c = Path({str(counter)!r})\n"
                "n = int(c.read_text()) + 1 if c.exists() else 1\n"
                "c.write_text(str(n))\n"
                "r = {'executed_seeds': 5, 'passed_seeds': 5, 'failed_seeds': 0, "
                "'sut_calls': 25, 'oracle_checks': 10, 'total_faults': 2, "
                "'sample_trace_hashes': {'1': f'0xhash{n}'}}\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'], 'w').write(json.dumps(r))\n",
                encoding="utf-8",
            )
            bad = run_dst(f"{sys.executable} {nondet_script}", cwd=td, determinism_check=True)
            self.assertEqual(bad["verdict"], "nondeterministic", bad)
            self.assertTrue(bad.get("hash_diffs"))

    def test_full_replay_lifecycle_and_anti_cheating_gate(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            sut = root / "sut.py"
            driver = root / "driver.py"
            bundle = root / "bundle.json"

            sut.write_text("MODE = 'bug'\n", encoding="utf-8")
            driver.write_text(
                "import json, os, sys\n"
                "import sut\n"
                "seed = int(os.environ.get('RUNTWICE_DST_SEED', '7'))\n"
                "rec_path = os.environ['RUNTWICE_DST_RECEIPT']\n"
                "if sut.MODE == 'bug':\n"
                "    rec = {'executed_seeds': 10, 'passed_seeds': 9, 'failed_seeds': 1, "
                "'sut_calls': 20, 'oracle_checks': 10, 'total_faults': 2, "
                "'first_failing_seed': seed, 'failure_reason': 'torn write', "
                "'failure_trace_hash': '0xdeadbeef'}\n"
                "    open(rec_path, 'w').write(json.dumps(rec))\n"
                "    sys.exit(1)\n"
                "elif sut.MODE == 'hash_drift':\n"
                "    rec = {'executed_seeds': 1, 'passed_seeds': 0, 'failed_seeds': 1, "
                "'sut_calls': 2, 'oracle_checks': 1, 'total_faults': 1, "
                "'first_failing_seed': seed, 'failure_reason': 'torn write', "
                "'failure_trace_hash': '0xcafebabe'}\n"
                "    open(rec_path, 'w').write(json.dumps(rec))\n"
                "    sys.exit(1)\n"
                "elif sut.MODE == 'cheat':\n"
                "    rec = {'executed_seeds': 1, 'passed_seeds': 1, 'failed_seeds': 0, "
                "'sut_calls': 1, 'oracle_checks': 0, 'total_faults': 0}\n"
                "    open(rec_path, 'w').write(json.dumps(rec))\n"
                "    sys.exit(0)\n"
                "else:\n"
                "    rec = {'executed_seeds': 1, 'passed_seeds': 1, 'failed_seeds': 0, "
                "'sut_calls': 5, 'oracle_checks': 5, 'total_faults': 1}\n"
                "    open(rec_path, 'w').write(json.dumps(rec))\n"
                "    sys.exit(0)\n",
                encoding="utf-8",
            )

            cmd = f"{sys.executable} -B {driver.name}"
            r1 = run_dst(cmd, cwd=root, sut_paths=(sut.name,), driver_paths=(driver.name,), bundle_out=bundle)
            self.assertEqual(r1["verdict"], "fail", r1)
            self.assertTrue(bundle.is_file())

            # 1. Unchanged -> REPRODUCED_VERIFIED
            rep1 = replay_dst(bundle)
            self.assertEqual(rep1["verdict"], "reproduced", rep1)
            self.assertEqual(rep1["replay_status"], "REPRODUCED_VERIFIED")

            # 2. Unchanged input digest but altered trace hash (simulated via cmd override) -> TRACE_HASH_MISMATCH
            alt_driver = root / "alt_hash.py"
            alt_driver.write_text(
                "import json, os, sys\n"
                "rec = {'executed_seeds': 1, 'passed_seeds': 0, 'failed_seeds': 1, "
                "'sut_calls': 2, 'oracle_checks': 1, 'first_failing_seed': 7, "
                "'failure_reason': 'torn write', 'failure_trace_hash': '0x999999'}\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'], 'w').write(json.dumps(rec))\n"
                "sys.exit(1)\n",
                encoding="utf-8",
            )
            rep_hash = replay_dst(bundle, cmd_override=f"{sys.executable} {alt_driver.name}")
            self.assertEqual(rep_hash["verdict"], "nondeterministic", rep_hash)
            self.assertEqual(rep_hash["replay_status"], "TRACE_HASH_MISMATCH")

            # 3. Unchanged input digest but suddenly exits 0 -> NOT_REPRODUCED_NONDETERMINISTIC
            flaky_ok = root / "flaky_ok.py"
            flaky_ok.write_text(
                "import json, os\n"
                "open(os.environ['RUNTWICE_DST_RECEIPT'], 'w').write(json.dumps("
                "{'executed_seeds': 1, 'sut_calls': 1, 'oracle_checks': 1}))\n",
                encoding="utf-8",
            )
            rep_flaky = replay_dst(bundle, cmd_override=f"{sys.executable} {flaky_ok.name}")
            self.assertEqual(rep_flaky["verdict"], "nondeterministic", rep_flaky)
            self.assertEqual(rep_flaky["replay_status"], "NOT_REPRODUCED_NONDETERMINISTIC")

            # 4. Changed SUT where AI cheated by dropping oracle checks -> FALSE_GREEN_REJECTED
            sut.write_text("MODE = 'cheat'\n", encoding="utf-8")
            rep_cheat = replay_dst(bundle)
            self.assertEqual(rep_cheat["verdict"], "false_green_rejected", rep_cheat)
            self.assertEqual(rep_cheat["replay_status"], "FALSE_GREEN_REJECTED")

            # 5. Changed SUT with genuine fix + verified SUT/oracle execution -> NOT_REPRODUCED_AFTER_CHANGE
            sut.write_text("MODE = 'fixed'\n", encoding="utf-8")
            rep_fix = replay_dst(bundle)
            self.assertEqual(rep_fix["verdict"], "fixed", rep_fix)
            self.assertEqual(rep_fix["replay_status"], "NOT_REPRODUCED_AFTER_CHANGE")

    def test_cli_dst_audit_and_help(self):
        hp = _cli("dst", "--help")
        self.assertEqual(hp.returncode, 0, hp.stderr)
        self.assertIn("executed_seeds", hp.stdout)

        bad = _cli(
            "dst", "audit", "-", "--require-faults", "--json",
            stdin_text=json.dumps({"executed_seeds": 10, "sut_calls": 10, "oracle_checks": 0, "total_faults": 0}),
        )
        self.assertEqual(bad.returncode, 2, bad.stdout + bad.stderr)
        self.assertEqual(json.loads(bad.stdout)["verdict"], "false_green_rejected")

        good = _cli(
            "dst", "audit", "-", "--min-seeds", "5", "--require-faults", "--json",
            stdin_text=json.dumps({"executed_seeds": 10, "sut_calls": 20, "oracle_checks": 10, "total_faults": 3}),
        )
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        self.assertEqual(json.loads(good.stdout)["verdict"], "pass")


if __name__ == "__main__":
    unittest.main()
