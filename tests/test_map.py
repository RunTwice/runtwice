"""Tests for `runtwice map`, slim method cards, decoupling, i18n parity, and bundled SKILL.md."""

import io
import json
import re
import tempfile
import unittest
import xml.etree.ElementTree as ET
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
SITE_BASE = "https://runtwice.github.io/runtwice/"
LOCALES = ("en", "zh-CN", "zh-TW", "ja", "ko", "es", "fr", "de", "pt-BR")
ALL_TOPIC_IDS = tuple(item["id"] for item in TOPICS)
REL_MD_LINK_RE = re.compile(r"\]\(([^)]+)\)")
REL_HTML_ATTR_RE = re.compile(r'(?:href|src|srcset)="([^"]+)"')


def _invoke(*args: str) -> tuple[int, str]:
    buf = io.StringIO()
    with redirect_stdout(buf):
        rc = cli.main(list(args))
    return rc, buf.getvalue()


def _is_external(target: str) -> bool:
    return target.startswith(("http://", "https://", "mailto:", "#"))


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

    def test_first_run_suggestions_resolve_to_installed_cards(self):
        rc, text = _invoke("map")
        self.assertEqual(rc, 0)
        suggestions = re.findall(r"^  .+? +runtwice map ([a-z]+)$", text, re.MULTILINE)
        self.assertTrue({"compose", "mutation", "property", "formal", "dst", "perf"} <= set(suggestions))
        for topic in suggestions:
            with self.subTest(topic=topic):
                status, data = _invoke("map", topic, "--json")
                self.assertEqual(status, 0)
                self.assertEqual(json.loads(data)["id"], topic)

    def test_behavior_shortcut_aliases_resolve_to_canonical_cards(self):
        expected = {
            "stateful": "property",
            "metamorphic": "differential",
            "semantic": "invariants",
            "combinatorial": "property",
            "recovery": "dst",
            "temporal": "dst",
            "consistency": "differential",
            "history": "concurrency",
        }
        rc_list, list_out = _invoke("map", "--json")
        self.assertEqual(rc_list, 0)
        self.assertEqual(len(json.loads(list_out)["topics"]), 16)

        rc_txt, txt = _invoke("map")
        self.assertEqual(rc_txt, 0)
        self.assertIn("Shortcut aliases:", txt)
        for alias in expected:
            self.assertIn(alias, txt)

        for alias, target in expected.items():
            with self.subTest(alias=alias):
                rc, out = _invoke("map", alias, "--json")
                self.assertEqual(rc, 0)
                card = json.loads(out)
                self.assertEqual(card["id"], target)
                self.assertEqual(card["resolved_from"], alias)
                self.assertTrue(card["focus"])
                self.assertIsNone(SISTER_REPO_RE.search(card["focus"]))

                rc_t, out_t = _invoke("map", alias)
                self.assertEqual(rc_t, 0)
                self.assertTrue(out_t.startswith(f"Focus ({alias} -> {target}): "))

        rc_bad, out_bad = _invoke("map", "unknown_alias", "--json")
        self.assertEqual(rc_bad, 2)
        payload = json.loads(out_bad)
        self.assertEqual(payload["verdict"], "invalid")
        self.assertIn("aliases:", payload["reason"])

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

    def test_multilingual_readme_and_static_site(self):
        expected_urls = {loc: (SITE_BASE if loc == "en" else f"{SITE_BASE}{loc}/") for loc in LOCALES}
        for loc in LOCALES:
            readme_path = REPO_ROOT / ("README.md" if loc == "en" else f"docs/{loc}/README.md")
            self.assertTrue(readme_path.is_file(), f"missing {readme_path}")
            rtext = readme_path.read_text(encoding="utf-8")

            # Every README links to every other locale and covers all 16 topic IDs.
            for other in LOCALES:
                if other == loc:
                    continue
                if loc == "en":
                    expected_link = f"docs/{other}/README.md"
                elif other == "en":
                    expected_link = "../../README.md"
                else:
                    expected_link = f"../{other}/README.md"
                self.assertIn(f'href="{expected_link}"', rtext, f"{readme_path} missing link to {other}")
            for tid in ALL_TOPIC_IDS:
                self.assertIn(f"`{tid}`", rtext, f"{readme_path} missing topic {tid}")

            # Every relative link/asset inside the README resolves on disk.
            for raw_target in REL_MD_LINK_RE.findall(rtext) + REL_HTML_ATTR_RE.findall(rtext):
                if _is_external(raw_target):
                    continue
                rel = raw_target.split("#", 1)[0].split("?", 1)[0]
                if not rel:
                    continue
                resolved = (readme_path.parent / rel).resolve()
                self.assertTrue(resolved.exists(), f"broken relative link {raw_target!r} in {readme_path}")

            # Static HTML page checks.
            html_path = REPO_ROOT / ("docs/index.html" if loc == "en" else f"docs/{loc}/index.html")
            self.assertTrue(html_path.is_file(), f"missing {html_path}")
            htext = html_path.read_text(encoding="utf-8")
            self.assertIn(f'lang="{loc}"', htext)
            self.assertIn(f'<link rel="canonical" href="{expected_urls[loc]}">', htext)
            self.assertIn('data-copy="', htext)
            self.assertIn('class="lang-menu"', htext)
            self.assertNotIn("hardlinked", htext)
            for alt_loc, alt_url in expected_urls.items():
                self.assertIn(f'<link rel="alternate" hreflang="{alt_loc}" href="{alt_url}">', htext)
            self.assertIn(f'<link rel="alternate" hreflang="x-default" href="{SITE_BASE}">', htext)

            prefix = "" if loc == "en" else "../"
            self.assertIn(f'href="{prefix}style.css"', htext)
            self.assertIn(f'src="{prefix}logo-light.svg"', htext)
            self.assertIn(f'srcset="{prefix}logo-dark.svg"', htext)
            self.assertIn(f'href="{prefix}favicon.svg"', htext)
            self.assertIn('property="og:image"', htext)
            self.assertIn('name="twitter:card" content="summary_large_image"', htext)
            self.assertIn('class="table-scroll"', htext)
            for asset in ("style.css", "logo-light.svg", "logo-dark.svg", "favicon.svg", "og-image.png"):
                self.assertTrue((html_path.parent / f"{prefix}{asset}").resolve().is_file())

        # Design Language v1.0.0 & OG PNG checks.
        css_text = (REPO_ROOT / "docs/style.css").read_text(encoding="utf-8")
        for token in ("RunTwice Design Language v1.0.0", "#0f172a", "prefers-color-scheme: dark", "#080e1a", "--rt-accent: #006b5b"):
            self.assertIn(token, css_text)
        og_bytes = (REPO_ROOT / "docs/og-image.png").read_bytes()
        self.assertTrue(og_bytes.startswith(b"\x89PNG\r\n\x1a\n"))
        w = int.from_bytes(og_bytes[16:20], "big")
        h = int.from_bytes(og_bytes[20:24], "big")
        self.assertEqual((w, h), (1200, 630))

        # Sitemap XML & robots.txt verification.
        sitemap_path = REPO_ROOT / "docs/sitemap.xml"
        tree = ET.parse(sitemap_path)
        root = tree.getroot()
        sm_ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xhtml": "http://www.w3.org/1999/xhtml"}
        urls = root.findall("sm:url", sm_ns)
        groups = {url: expected_urls for url in expected_urls.values()}
        for slug in ("test-prioritization", "agent-test-order", "stronger-tests", "verify-a-fix", "sqlite-pagination", "one-hop-skill", "layerfs-field-test"):
            guides = {loc: f"{expected_urls[loc]}{slug}/" for loc in ("en", "zh-CN")}
            for loc, url in guides.items():
                groups[url] = guides
                home = REPO_ROOT / "docs" / ("" if loc == "en" else loc)
                self.assertIn(f'href="{slug}/"', (home / "index.html").read_text(encoding="utf-8"))
                page = home / slug / "index.html"
                guide = page.read_text(encoding="utf-8")
                self.assertIn(f'<link rel="canonical" href="{url}">', guide)
                for lang, link in {**guides, "x-default": guides["en"]}.items():
                    self.assertIn(f'hreflang="{lang}" href="{link}"', guide)
                if slug == "test-prioritization":
                    self.assertIn('id="calculator"', guide)
                    self.assertIn('priority.js"', guide)
                    self.assertEqual(guide.count("<output>"), 3)
                for raw_target in REL_HTML_ATTR_RE.findall(guide):
                    if not _is_external(raw_target):
                        dest = page.parent / raw_target.split("#", 1)[0]
                        self.assertTrue(dest.exists(), f"broken link {raw_target!r} in {page}")

        self.assertEqual(len(urls), len(groups))
        seen_locs = set()
        for url_el in urls:
            loc_el = url_el.find("sm:loc", sm_ns)
            assert loc_el is not None and loc_el.text
            seen_locs.add(loc_el.text)
            alts = url_el.findall("xhtml:link", sm_ns)
            group = groups[loc_el.text]
            self.assertEqual(len(alts), len(group) + 1)
            self.assertEqual(
                {link.attrib["hreflang"]: link.attrib["href"] for link in alts},
                {**group, "x-default": group["en"]},
            )
        self.assertEqual(seen_locs, set(groups))

        # JSON-LD structured data sanity check on primary EN/ZH pages.
        for jpath in [REPO_ROOT / "docs/index.html", REPO_ROOT / "docs/zh-CN/index.html"]:
            m = re.search(r'<script type="application/ld\+json">(.*?)</script>', jpath.read_text(encoding="utf-8"), re.S)
            self.assertIsNotNone(m, f"missing JSON-LD in {jpath}")
            json.loads(m.group(1))
        for slug in ("test-prioritization", "agent-test-order", "stronger-tests", "verify-a-fix", "sqlite-pagination", "one-hop-skill", "layerfs-field-test"):
            for loc in ("en", "zh-CN"):
                jpath = REPO_ROOT / "docs" / (f"{slug}/index.html" if loc == "en" else f"{loc}/{slug}/index.html")
                m = re.search(r'<script type="application/ld\+json">(.*?)</script>', jpath.read_text(encoding="utf-8"), re.S)
                self.assertIsNotNone(m, f"missing JSON-LD in {jpath}")
                json.loads(m.group(1))

        robots = (REPO_ROOT / "docs/robots.txt").read_text(encoding="utf-8")
        self.assertIn(f"Sitemap: {SITE_BASE}sitemap.xml", robots)

    def test_public_install_instructions_match_the_package(self):
        from runtwice import __version__

        docs = REPO_ROOT / "docs"
        install = f"uv tool install git+https://github.com/RunTwice/runtwice.git@v{__version__}"
        self.assertEqual((docs / "llms.txt").read_bytes(), (REPO_ROOT / "llms.txt").read_bytes())
        self.assertIn(install, (docs / "llms.txt").read_text(encoding="utf-8"))
        for loc in LOCALES:
            base = docs if loc == "en" else docs / loc
            readme = (REPO_ROOT if loc == "en" else base) / "README.md"
            for page in [readme, base / "index.html"]:
                self.assertIn(install, page.read_text(encoding="utf-8"), str(page))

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
