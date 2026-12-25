import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from runtwice import __main__ as cli


def invoke(*args):
    with patch.object(sys, "argv", ["runtwice", *args]), \
         patch.object(sys, "stdout", new_callable=io.StringIO) as out:
        code = cli.main()
        return code, out.getvalue()


class SetupTests(unittest.TestCase):
    def test_setup_dry_run_install_and_check(self):
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / "skill-dest"
            # Check before install -> exit 1
            code, out = invoke("setup", "--target-dir", str(dest), "--check", "--json")
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(out)["installed"])

            # Dry run does not create file
            code, out = invoke("setup", "--target-dir", str(dest), "--dry-run", "--json")
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["would_write"])
            self.assertFalse((dest / "SKILL.md").exists())

            # Install creates SKILL.md
            code, out = invoke("setup", "--target-dir", str(dest), "--json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["action"], "installed")
            self.assertTrue((dest / "SKILL.md").is_file())

            # Second install is unchanged and check passes
            code, out = invoke("setup", "--target-dir", str(dest), "--json")
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(out)["action"], "unchanged")

            code, out = invoke("setup", "--target-dir", str(dest), "--check", "--json")
            self.assertEqual(code, 0)
            self.assertTrue(json.loads(out)["up_to_date"])

    def test_setup_project_client_uses_cwd(self):
        with tempfile.TemporaryDirectory() as tmp:
            code, out = invoke("setup", "--client", "project", "--cwd", tmp, "--json")
            self.assertEqual(code, 0)
            data = json.loads(out)
            self.assertTrue(Path(data["destination"]).is_file())
            self.assertIn(".agents/skills/runtwice/SKILL.md", data["destination"])

    def test_packaged_and_repo_skill_match(self):
        root = Path(__file__).resolve().parent.parent
        repo_skill = (root / "skills" / "runtwice" / "SKILL.md").read_bytes()
        pkg_skill = (root / "runtwice" / "SKILL.md").read_bytes()
        self.assertEqual(repo_skill, pkg_skill)
