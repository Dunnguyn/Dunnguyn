"""Automated validation and unit tests for Dunnguyn GitHub Profile."""

from __future__ import annotations

import json
import re
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_github_data import compute_streaks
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

    def test_readme_internal_asset_paths_exist(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        refs = re.findall(r'(?:src|srcset)="(\./assets/[^"]+)"', readme)
        self.assertGreater(len(refs), 0, "README must reference internal SVG assets")
        for ref in refs:
            target = ROOT / ref.lstrip("./")
            with self.subTest(asset=ref):
                self.assertTrue(target.exists(), f"Missing asset referenced in README: {ref}")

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


class TestGenerators(unittest.TestCase):
    def test_compute_streaks(self) -> None:
        days = [
            {"date": "2026-01-01", "count": 2, "level": 1},
            {"date": "2026-01-02", "count": 3, "level": 2},
            {"date": "2026-01-03", "count": 0, "level": 0},
            {"date": "2026-01-04", "count": 5, "level": 3},
        ]
        active, _current, longest = compute_streaks(days)
        self.assertEqual(active, 3)
        self.assertEqual(longest, 2)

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
