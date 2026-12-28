"""Automated validation, regression, and unit tests for Dunnguyn GitHub Profile."""

from __future__ import annotations

import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_github_data import _parse_public_calendar_html, compute_streaks
from generate_contribution_3d import render_3d_calendar_svg
from generate_stats import render_stats_svg


class TestProfileAssetsAndConfig(unittest.TestCase):
    def test_profile_json_valid(self) -> None:
        cfg_path = ROOT / "config" / "profile.json"
        self.assertTrue(cfg_path.exists(), "config/profile.json must exist")
        data = json.loads(cfg_path.read_text(encoding="utf-8"))
        self.assertEqual(data["profile"]["username"], "Dunnguyn")
        self.assertEqual(data["profile"]["english_name"], "Katy Nguyễn")

    def test_all_svgs_valid_xml(self) -> None:
        svgs = list((ROOT / "assets").rglob("*.svg"))
        self.assertGreaterEqual(len(svgs), 10, "Expected at least 10 SVG assets")
        for svg_path in svgs:
            with self.subTest(svg=str(svg_path.relative_to(ROOT))):
                content = svg_path.read_text(encoding="utf-8")
                root = ET.fromstring(content)
                self.assertTrue(root.tag.endswith("svg"))

    def test_no_svg_transform_overridden_by_css_animation(self) -> None:
        """Regression test (UI-001): SVG elements with static transform must not use CSS transform animations."""
        keyframe_block_pat = re.compile(r"@keyframes\s+([\w-]+)\s*\{(.*?)\}\s*(?=\.|@|$)", re.S)
        class_anim_pat = re.compile(r"\.([\w-]+)\s*\{[^}]*animation\s*:\s*([\w-]+)")
        for svg_path in (ROOT / "assets").rglob("*.svg"):
            content = svg_path.read_text(encoding="utf-8")
            root = ET.fromstring(content)
            styles = "\n".join(el.text or "" for el in root.iter() if el.tag.endswith("style"))
            if not styles:
                continue
            transform_keyframes = {
                name
                for name, body in keyframe_block_pat.findall(styles)
                if "transform" in body
            }
            if not transform_keyframes:
                continue
            animated_classes = {
                cls
                for cls, kf in class_anim_pat.findall(styles)
                if kf in transform_keyframes
            }
            for el in root.iter():
                if "transform" in el.attrib and "class" in el.attrib:
                    el_classes = set(el.attrib["class"].split())
                    overlap = el_classes & animated_classes
                    with self.subTest(svg=str(svg_path.relative_to(ROOT)), tag=el.tag):
                        self.assertFalse(
                            overlap,
                            f"Element in {svg_path.name} combines SVG transform with CSS transform animation class(es): {overlap}",
                        )

    def test_snake_svg_css_colors_have_hash_prefix(self) -> None:
        """Regression test: Platane/snk CSS custom properties must use valid #hex colors."""
        color_var_pat = re.compile(r"(--(?:cs|ce|c[0-4]))\s*:\s*([^;}\s]+)")
        valid_hex_pat = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")
        for name in ("snake-light.svg", "snake-dark.svg"):
            path = ROOT / "assets" / "generated" / name
            content = path.read_text(encoding="utf-8")
            matches = color_var_pat.findall(content)
            self.assertGreater(len(matches), 0, f"Expected CSS color variables in {name}")
            for var_name, val in matches:
                with self.subTest(file=name, var=var_name, val=val):
                    self.assertRegex(
                        val,
                        valid_hex_pat,
                        f"Invalid CSS color '{val}' for {var_name} in {name} (missing #?)",
                    )

    def test_workflows_pin_actions_and_encode_snake_colors(self) -> None:
        sha_pat = re.compile(r"uses:\s+[^@\s]+@([0-9a-f]{40})\b")
        uses_pat = re.compile(r"uses:\s+([^\s]+)")
        for wf_name in ("validate-profile.yml", "update-profile.yml"):
            wf_text = (ROOT / ".github" / "workflows" / wf_name).read_text(encoding="utf-8")
            uses_refs = uses_pat.findall(wf_text)
            self.assertGreater(len(uses_refs), 0)
            for ref in uses_refs:
                with self.subTest(workflow=wf_name, action=ref):
                    self.assertIsNotNone(
                        sha_pat.search(f"uses: {ref}"),
                        f"Action '{ref}' in {wf_name} should be pinned to a 40-char commit SHA",
                    )
        update_wf = (ROOT / ".github" / "workflows" / "update-profile.yml").read_text(encoding="utf-8")
        self.assertIn("color_snake=%23", update_wf)
        self.assertIn("color_dots=%23", update_wf)

    def test_readme_internal_asset_paths_exist(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|srcset)="(\./assets/[^"]+)"', readme)
        self.assertGreater(len(refs), 0, "README must reference internal SVG assets")
        for ref in refs:
            target = ROOT / ref.lstrip("./")
            with self.subTest(asset=ref):
                self.assertTrue(target.exists(), f"Missing asset referenced in README: {ref}")

    def test_light_dark_svg_pairs_complete(self) -> None:
        required_pairs = [
            ("assets/banners/hero-light.svg", "assets/banners/hero-dark.svg"),
            ("assets/animations/typing-light.svg", "assets/animations/typing-dark.svg"),
            ("assets/generated/stats-light.svg", "assets/generated/stats-dark.svg"),
            ("assets/generated/snake-light.svg", "assets/generated/snake-dark.svg"),
            ("assets/generated/contribution-3d-light.svg", "assets/generated/contribution-3d-dark.svg"),
            ("assets/mascots/mochi-emblem-light.svg", "assets/mascots/mochi-emblem-dark.svg"),
        ]
        for light_rel, dark_rel in required_pairs:
            with self.subTest(pair=(light_rel, dark_rel)):
                self.assertTrue((ROOT / light_rel).exists(), f"Missing {light_rel}")
                self.assertTrue((ROOT / dark_rel).exists(), f"Missing {dark_rel}")

    def test_featured_repo_urls_in_readme_match_config(self) -> None:
        cfg = json.loads((ROOT / "config" / "profile.json").read_text(encoding="utf-8"))
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for repo in cfg.get("featured_public_repos", []):
            expected_url = f"https://github.com/Dunnguyn/{repo}"
            with self.subTest(repo=repo):
                self.assertIn(expected_url, readme, f"Featured repo URL missing from README: {expected_url}")
        for repo in cfg.get("secondary_public_repos", []):
            expected_url = f"https://github.com/Dunnguyn/{repo}"
            with self.subTest(secondary_repo=repo):
                self.assertIn(expected_url, readme, f"Secondary repo URL missing from README: {expected_url}")

    def test_no_medreview_in_profile_visible_content(self) -> None:
        visible_paths = [
            ROOT / "README.md",
            ROOT / "config" / "profile.json",
            *list((ROOT / "assets").rglob("*.svg")),
            *list((ROOT / "scripts").glob("*.py")),
        ]
        for path in visible_paths:
            text = path.read_text(encoding="utf-8", errors="ignore")
            with self.subTest(file=str(path.relative_to(ROOT))):
                self.assertNotIn(
                    "medreview",
                    text.lower(),
                    f"MedReview reference must not appear in profile-visible file: {path.relative_to(ROOT)}",
                )

    def test_no_hardcoded_secrets(self) -> None:
        secret_patterns = [
            re.compile(r"ghp_[A-Za-z0-9]{20,}"),
            re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
            re.compile(r"sk-[A-Za-z0-9]{20,}"),
        ]
        for path in ROOT.rglob("*"):
            if path.is_dir() or ".git" in path.parts or "__pycache__" in path.parts:
                continue
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for pat in secret_patterns:
                self.assertIsNone(
                    pat.search(text),
                    f"Potential hardcoded secret found in {path.relative_to(ROOT)}",
                )


class TestGeneratorsAndDataReliability(unittest.TestCase):
    def test_compute_streaks_handles_missing_dates(self) -> None:
        days = [
            {"date": "2026-01-01", "count": 2, "level": 1},
            # 2026-01-02 intentionally missing -> must break streak
            {"date": "2026-01-03", "count": 5, "level": 3},
            {"date": "2026-01-04", "count": 3, "level": 2},
        ]
        active, current, longest = compute_streaks(days, reference_date=date(2026, 1, 5))
        self.assertEqual(active, 3)
        self.assertEqual(longest, 2)
        self.assertEqual(current, 2)

    def test_compute_streaks_empty(self) -> None:
        self.assertEqual(compute_streaks([]), (0, 0, 0))

    def test_parse_public_calendar_raises_on_unparseable_html(self) -> None:
        with self.assertRaises(RuntimeError):
            _parse_public_calendar_html("<html><body>No calendar here</body></html>")

    def test_parse_public_calendar_marks_estimated_without_tooltips(self) -> None:
        html = (
            "12 contributions in the last year "
            '<td data-date="2026-01-01" data-level="2"></td>'
            '<td data-date="2026-01-02" data-level="0"></td>'
        )
        total, weeks, estimated = _parse_public_calendar_html(html)
        self.assertEqual(total, 12)
        self.assertEqual(len(weeks), 1)
        self.assertTrue(estimated)

    def test_render_stats_and_3d_svgs(self) -> None:
        sample = {
            "username": "Dunnguyn",
            "fetched_at": "2026-12-28 00:00 UTC",
            "scope_note": "Public repositories & GitHub contribution calendar",
            "total_contributions": 120,
            "active_days": 45,
            "current_streak": 4,
            "longest_streak": 12,
            "public_repos": 25,
            "total_stars": 3,
            "top_languages": [{"name": "Python", "count": 10, "percent": 71.4}],
            "weeks": [[{"date": "2026-12-28", "count": 4, "level": 3}] * 7],
        }
        for mode in ("light", "dark"):
            stats_svg = render_stats_svg(sample, mode=mode)
            ET.fromstring(stats_svg)
            garden_svg = render_3d_calendar_svg(sample, mode=mode)
            ET.fromstring(garden_svg)


if __name__ == "__main__":
    unittest.main()
