"""Generate Quiet Elegance (V2.0) Light & Dark Mode GitHub Stats SVGs."""

from __future__ import annotations

from html import escape
from typing import Any

LANG_COLORS_LIGHT = ["#B29AA5", "#8FA899", "#A89BB9", "#9EA3B0", "#C5B4A3"]
LANG_COLORS_DARK = ["#C4B6D6", "#A8C3B2", "#B29AA5", "#8E96A8", "#C8B8A6"]

THEMES = {
    "light": {
        "bg": "#FAF8F5",
        "surface": "#FFFFFF",
        "border": "#E7E2DC",
        "rule": "#E7E2DC",
        "title": "#39363E",
        "muted": "#746E78",
        "bar_bg": "#EFECE6",
        "accent": "#B29AA5",
        "langs": LANG_COLORS_LIGHT,
    },
    "dark": {
        "bg": "#17191F",
        "surface": "#1E2129",
        "border": "#2C303C",
        "rule": "#2C303C",
        "title": "#F1EFEB",
        "muted": "#B8B5BF",
        "bar_bg": "#242730",
        "accent": "#C4B6D6",
        "langs": LANG_COLORS_DARK,
    },
}


def render_stats_svg(data: dict[str, Any], mode: str = "light") -> str:
    """Render a compact, editorial GitHub Stats SVG for the given theme mode."""
    t = THEMES[mode]
    username = escape(str(data.get("username", "Dunnguyn")))
    total_contribs = int(data.get("total_contributions", 0))
    active_days = int(data.get("active_days", 0))
    current_streak = int(data.get("current_streak", 0))
    longest_streak = int(data.get("longest_streak", 0))
    public_repos = int(data.get("public_repos", 0))
    total_stars = int(data.get("total_stars", 0))
    langs = data.get("top_languages", [])[:5]
    scope_note = escape(str(data.get("scope_note", "Public GitHub data")))
    fetched_at = escape(str(data.get("fetched_at", "")))

    metrics = [
        ("Contributions (365d)", f"{total_contribs:,}"),
        ("Active Days", f"{active_days:,}"),
        ("Current Streak", f"{current_streak}d"),
        ("Longest Streak", f"{longest_streak}d"),
        ("Public Repos", f"{public_repos:,}"),
        ("Stars", f"{total_stars:,}"),
    ]

    metric_cells = []
    for idx, (label, val) in enumerate(metrics):
        col = idx % 3
        row = idx // 3
        x = 32 + col * 184
        y = 74 + row * 68
        metric_cells.append(
            f'  <g transform="translate({x}, {y})">\n'
            f'    <text x="0" y="14" font-family="\'Segoe UI\', -apple-system, sans-serif" font-size="11" font-weight="500" letter-spacing="0.4" fill="{t["muted"]}">{escape(label.upper())}</text>\n'
            f'    <text x="0" y="42" font-family="Georgia, \'Times New Roman\', serif" font-size="24" font-weight="400" fill="{t["title"]}">{escape(val)}</text>\n'
            f'  </g>'
        )

    lang_rows = []
    bar_width = 228
    for idx, lang in enumerate(langs):
        y = 86 + idx * 24
        color = t["langs"][idx % len(t["langs"])]
        pct = float(lang.get("percent", 0.0))
        fill_w = max(3, round((pct / 100.0) * bar_width, 1))
        name = escape(str(lang.get("name", "Other")))
        lang_rows.append(
            f'  <g transform="translate(616, {y})">\n'
            f'    <text x="0" y="0" font-family="\'Segoe UI\', -apple-system, sans-serif" font-size="11.5" font-weight="500" fill="{t["title"]}">{name}</text>\n'
            f'    <text x="{bar_width}" y="0" text-anchor="end" font-family="\'Segoe UI\', -apple-system, sans-serif" font-size="11" fill="{t["muted"]}">{pct:.1f}%</text>\n'
            f'    <rect x="0" y="6" width="{bar_width}" height="4" rx="2" fill="{t["bar_bg"]}"/>\n'
            f'    <rect x="0" y="6" width="{fill_w}" height="4" rx="2" fill="{color}"/>\n'
            f'  </g>'
        )

    if not lang_rows:
        lang_rows.append(
            f'  <text x="616" y="106" font-family="\'Segoe UI\', -apple-system, sans-serif" font-size="12" fill="{t["muted"]}">No public language data yet</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 236" width="880" height="236" role="img" aria-labelledby="stats-v2-title-{mode}">
  <title id="stats-v2-title-{mode}">GitHub Activity Summary for {username}</title>
  <rect x="0.75" y="0.75" width="878.5" height="234.5" rx="10" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>

  <!-- Header -->
  <text x="32" y="38" font-family="Georgia, 'Times New Roman', serif" font-size="18" font-weight="400" fill="{t["title"]}">Activity Overview</text>
  <text x="848" y="37" text-anchor="end" font-family="'Segoe UI', -apple-system, sans-serif" font-size="11" fill="{t["muted"]}">@{username} · Updated {fetched_at}</text>
  <line x1="32" y1="52" x2="848" y2="52" stroke="{t["rule"]}" stroke-width="1"/>

  <!-- Left: 6 Compact Metrics -->
{chr(10).join(metric_cells)}

  <!-- Vertical Hairline Divider -->
  <line x1="588" y1="68" x2="588" y2="194" stroke="{t["rule"]}" stroke-width="1"/>

  <!-- Right: Top Languages -->
  <text x="616" y="68" font-family="'Segoe UI', -apple-system, sans-serif" font-size="10.5" font-weight="600" letter-spacing="0.8" fill="{t["muted"]}">PRIMARY LANGUAGES</text>
{chr(10).join(lang_rows)}

  <!-- Footer Scope Note -->
  <text x="32" y="218" font-family="'Segoe UI', -apple-system, sans-serif" font-size="10.5" fill="{t["muted"]}">{scope_note}</text>
</svg>
"""
