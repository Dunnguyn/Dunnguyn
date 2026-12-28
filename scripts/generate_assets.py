"""Orchestrate fetching GitHub data and atomically generating profile SVGs.

If data fetching or XML validation fails, existing valid SVGs are preserved
untouched so the profile never breaks.
"""

from __future__ import annotations

import json
import os
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from fetch_github_data import DEFAULT_USERNAME, fetch_github_data
from generate_contribution_3d import render_3d_calendar_svg
from generate_stats import render_stats_svg


def _write_validated_svg(path: Path, svg_content: str) -> None:
    """Validate XML syntax before atomically replacing the target file."""
    ET.fromstring(svg_content)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(".svg.tmp")
    tmp_path.write_text(svg_content, encoding="utf-8")
    os.replace(tmp_path, path)


def main() -> int:
    username = os.environ.get("GITHUB_USERNAME", DEFAULT_USERNAME)
    out_dir = ROOT / "assets" / "generated"

    try:
        data = fetch_github_data(username)
    except Exception as exc:
        print(f"[WARN] Failed to fetch live GitHub data; keeping last-known-good assets: {exc}", file=sys.stderr)
        return 1

    if not data.get("weeks"):
        print("[WARN] Contribution calendar is empty; keeping last-known-good assets.", file=sys.stderr)
        return 1

    outputs = {
        out_dir / "stats-light.svg": render_stats_svg(data, mode="light"),
        out_dir / "stats-dark.svg": render_stats_svg(data, mode="dark"),
        out_dir / "contribution-3d-light.svg": render_3d_calendar_svg(data, mode="light"),
        out_dir / "contribution-3d-dark.svg": render_3d_calendar_svg(data, mode="dark"),
    }

    for path, content in outputs.items():
        _write_validated_svg(path, content)
        print(f"[OK] Generated {path.relative_to(ROOT)}")

    # Export sanitized public contribution data for the Interactive 3D GitHub Pages view
    pages_data_path = ROOT / "docs" / "data" / "contributions.json"
    pages_data_path.parent.mkdir(parents=True, exist_ok=True)
    export_payload = {
        "username": data.get("username", username),
        "fetched_at": data.get("fetched_at", ""),
        "total_contributions": data.get("total_contributions", 0),
        "active_days": data.get("active_days", 0),
        "current_streak": data.get("current_streak", 0),
        "longest_streak": data.get("longest_streak", 0),
        "weeks": data.get("weeks", [])[-26:],
    }
    pages_data_path.write_text(json.dumps(export_payload, indent=2), encoding="utf-8")
    print(f"[OK] Exported {pages_data_path.relative_to(ROOT)}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
