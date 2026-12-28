"""Tests for `runtwice map`, slim method cards, decoupling, and bundled SKILL.md."""

import io
import json
import re
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from runtwice import __main__ as cli
from runtwice.guidance import TOPICS

REPO_ROOT = Path(__file__).resolve().parent.parent
STALE_V01_RE = re.compile(
    r"runtwice (?:guidance|run |blueprint|compare|check|verify|setup|dst )|runtwice\.prepare"
)
SISTER_REPO_RE = re.compile(r"\b(?:racepin|subsim)\b", re.IGNORECASE)
REQUIRED_CARD_SECTIONS = ("trigger", "experiment", "oracle", "pitfall", "discovery")


def _invoke(*args: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli.main(list(args))
    return rc, buf.getvalue()


class MapAndSkillTests(unittest.TestCase):
    def test_16_topics_ordered_entry_to_systems(self):
        rc, out = _invoke("map", "--json")
        self.assertEqual(rc, 0)
        ids = [row["id"] for row in json.loads(out)["topics"]]
        self.assertEqual(
            ids,
            [
                "compose", "baseline", "mutation", "property", "e2e", "usability",
                "fuzz", "differential", "invariants", "security", "perf", "compat", "interop",
                "formal", "concurrency", "dst",
            ],
        )
        for row in json.loads(out)["topics"]:
            self.assertIn(row["tier"], ("entry", "core", "systems"))
            self.assertIn(row["status"], ("native", "oss"))
            self.assertTrue(row["discovery_cues"])
            self.assertNotIn("recommended_tools", row)

        rc_txt, txt = _invoke("map")
        self.assertEqual(rc_txt, 0)
        self.assertIn("Discover:", txt)
        self.assertIn("runtwice audit", txt)
        self.assertIsNone(SISTER_REPO_RE.search(txt))

        for item in TOPICS:
            rc_c, card_out = _invoke("map", item["id"], "--json")
            self.assertEqual(rc_c, 0)
            card = json.loads(card_out)
            self.assertEqual(card["id"], item["id"])
            content = card["content"].strip()
            self.assertGreater(len(content), 120)
            lower = content.lower()
            for section in REQUIRED_CARD_SECTIONS:
                self.assertIn(section, lower, f"{item['id']} missing section cue {section!r}")

    def test_unknown_topic_and_all(self):
        rc, out = _invoke("map", "nonexistent", "--json")
        self.assertEqual(rc, 2)
        self.assertEqual(json.loads(out)["verdict"], "invalid")

        rc_all, out_all = _invoke("map", "--all", "--json")
        self.assertEqual(rc_all, 0)
        self.assertEqual(len(json.loads(out_all)["playbooks"]), 16)

    def test_no_stale_v01_commands_in_playbooks_or_skill(self):
        pb_dir = REPO_ROOT / "runtwice" / "playbooks"
        for md in sorted(pb_dir.glob("*.md")):
            text = md.read_text(encoding="utf-8")
            self.assertIsNone(STALE_V01_RE.search(text), f"stale v0.1 ref in {md.name}: {text}")
        for skill in (REPO_ROOT / "skills" / "runtwice" / "SKILL.md", REPO_ROOT / "runtwice" / "SKILL.md"):
            text = skill.read_text(encoding="utf-8")
            self.assertIsNone(STALE_V01_RE.search(text), f"stale v0.1 ref in {skill}")

    def test_no_sister_repo_coupling(self):
        targets = [
            REPO_ROOT / "README.md",
            REPO_ROOT / "llms.txt",
        ]
        for folder in (REPO_ROOT / "docs", REPO_ROOT / "runtwice", REPO_ROOT / "skills"):
            for p in sorted(folder.rglob("*")):
                if p.is_file() and "__pycache__" not in p.parts:
                    targets.append(p)
        for path in targets:
            text = path.read_text(encoding="utf-8", errors="ignore")
            match = SISTER_REPO_RE.search(text)
            self.assertIsNone(match, f"unexpected sister-repo reference in {path.relative_to(REPO_ROOT)}: {match}")

    def test_packaged_and_repo_skill_match_and_install_flow(self):
        repo_skill = (REPO_ROOT / "skills" / "runtwice" / "SKILL.md").read_bytes()
        pkg_skill = (REPO_ROOT / "runtwice" / "SKILL.md").read_bytes()
        self.assertEqual(repo_skill, pkg_skill)

        with tempfile.TemporaryDirectory(prefix="rt_skill_") as td:
            rc_dry, out_dry = _invoke("map", "--install-skill", "--target-dir", td, "--dry-run", "--json")
            self.assertEqual(rc_dry, 0)
            self.assertTrue(json.loads(out_dry)["would_write"])
            self.assertFalse((Path(td) / "SKILL.md").exists())

            rc_chk0, _ = _invoke("map", "--check", "--target-dir", td, "--json")
            self.assertEqual(rc_chk0, 1)

            rc_ins, out_ins = _invoke("map", "--install-skill", "--target-dir", td, "--json")
            self.assertEqual(rc_ins, 0)
            self.assertEqual(json.loads(out_ins)["action"], "installed")
            self.assertEqual((Path(td) / "SKILL.md").read_bytes(), repo_skill)

            rc_chk1, out_chk1 = _invoke("map", "--check", "--target-dir", td, "--json")
            self.assertEqual(rc_chk1, 0)
            self.assertTrue(json.loads(out_chk1)["up_to_date"])


if __name__ == "__main__":
    unittest.main()
