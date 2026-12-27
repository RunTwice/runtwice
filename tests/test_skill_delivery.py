"""Check the installed skill from a client's perspective, using isolated destinations."""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "runtwice" / "SKILL.md"


class SkillDeliveryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="rt skill ")
        self.addCleanup(temp.cleanup)
        self.home = Path(temp.name).resolve()
        self.project = self.home / "example project"
        self.project.mkdir()

    def run_map(self, *args, expected=0):
        proc = subprocess.run(
            [sys.executable, "-B", "-m", "runtwice", "map", *args, "--json"],
            cwd=ROOT,
            env={**os.environ, "HOME": str(self.home), "USERPROFILE": str(self.home)},
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(proc.returncode, expected, proc.stderr + proc.stdout)
        return json.loads(proc.stdout)

    def test_client_locations_and_reinstall(self):
        source = SKILL.read_bytes()
        paths = {
            "project": self.project / ".agents",
            "codex": self.home / ".codex",
            "claude": self.home / ".claude",
            "gemini": self.home / ".gemini",
        }
        for client, base in paths.items():
            with self.subTest(client=client):
                args = ("--client", client, "--cwd", str(self.project))
                dest = base / "skills" / "runtwice" / "SKILL.md"
                result = self.run_map("--install-skill", *args)
                self.assertEqual(Path(result["destination"]), dest)
                self.assertEqual(dest.read_bytes(), source)
                self.assertEqual(self.run_map("--install-skill", *args)["action"], "unchanged")

    def test_check_and_preview_preserve_local_edits_until_install(self):
        args = ("--cwd", str(self.project))
        dest = self.project / ".agents" / "skills" / "runtwice" / "SKILL.md"
        dest.parent.mkdir(parents=True)
        local = b"local edit\n"
        dest.write_bytes(local)

        stale = self.run_map("--check", *args, expected=1)
        self.assertTrue(stale["installed"])
        self.assertFalse(stale["up_to_date"])
        self.assertEqual(stale["installed_sha256"], hashlib.sha256(local).hexdigest())
        self.assertTrue(self.run_map("--install-skill", "--dry-run", *args)["would_write"])
        self.assertEqual(dest.read_bytes(), local)

        self.assertEqual(self.run_map("--install-skill", *args)["action"], "installed")
        self.assertEqual(dest.read_bytes(), SKILL.read_bytes())
        current = self.run_map("--check", *args)
        self.assertTrue(current["up_to_date"])
        self.assertEqual(current["installed_sha256"], hashlib.sha256(SKILL.read_bytes()).hexdigest())
