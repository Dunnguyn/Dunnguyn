"""Generate pastel Light & Dark Mode GitHub Stats Dashboard SVGs."""

from __future__ import annotations

from html import escape
from typing import Any

LANG_COLORS = [
    "#B9AAFA",  # Lavender Primary
    "#76EACD",  # Mint Secondary
    "#F0B9D5",  # Soft Rose
    "#9AD0F5",  # Soft Sky
    "#F6D6A8",  # Soft Peach
]

THEMES = {
    "light": {
        "bg": "#F8FAFC",
        "card_bg": "#FFFFFF",
        "card_alt": "#F5F0FF",
        "border": "#E5DCFA",
        "title": "#423850",
        "muted": "#72638E",
        "bar_bg": "#EFEAF9",
        "pill_bg": "#E6F8F2",
        "pill_text": "#2A6B5D",
    },
    "dark": {
        "bg": "#171C32",
        "card_bg": "#1E2440",
        "card_alt": "#242B4D",
        "border": "#343D66",
        "title": "#F8FAFC",
        "muted": "#B3A9D1",
        "bar_bg": "#2B3359",
        "pill_bg": "#1B3A3B",
        "pill_text": "#76EACD",
    },
}


def render_stats_svg(data: dict[str, Any], mode: str = "light") -> str:
    """Render the GitHub Stats Dashboard SVG for the given theme mode."""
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
        ("Total Contributions", f"{total_contribs:,}", "#B9AAFA"),
        ("Active Days", f"{active_days:,}", "#76EACD"),
        ("Current Streak", f"{current_streak}d", "#F0B9D5"),
        ("Longest Streak", f"{longest_streak}d", "#B9AAFA"),
        ("Public Repos", f"{public_repos:,}", "#76EACD"),
        ("Stars Received", f"{total_stars:,}", "#F0B9D5"),
    ]

    metric_cards = []
    for idx, (label, val, accent) in enumerate(metrics):
        col = idx % 3
        row = idx // 3
        x = 28 + col * 196
        y = 78 + row * 82
        metric_cards.append(
            f'  <g transform="translate({x}, {y})">\n'
            f'    <rect x="0" y="0" width="182" height="68" rx="14" fill="{t["card_bg"]}" stroke="{t["border"]}" stroke-width="1.2"/>\n'
            f'    <rect x="14" y="16" width="4" height="36" rx="2" fill="{accent}"/>\n'
            f'    <text x="28" y="31" font-family="\'Segoe UI\', Inter, sans-serif" font-size="11.5" font-weight="500" fill="{t["muted"]}">{escape(label)}</text>\n'
            f'    <text x="28" y="54" font-family="\'Segoe UI\', Inter, sans-serif" font-size="22" font-weight="700" fill="{t["title"]}">{escape(val)}</text>\n'
            f'  </g>'
        )

    lang_rows = []
    bar_width = 240
    for idx, lang in enumerate(langs):
        y = 104 + idx * 28
        color = LANG_COLORS[idx % len(LANG_COLORS)]
        pct = float(lang.get("percent", 0.0))
        fill_w = max(4, round((pct / 100.0) * bar_width, 1))
        name = escape(str(lang.get("name", "Other")))
        lang_rows.append(
            f'  <g transform="translate(640, {y})">\n'
            f'    <circle cx="6" cy="-4" r="4.5" fill="{color}"/>\n'
            f'    <text x="18" y="0" font-family="\'Segoe UI\', Inter, sans-serif" font-size="12" font-weight="600" fill="{t["title"]}">{name}</text>\n'
            f'    <text x="{bar_width + 10}" y="0" text-anchor="end" font-family="\'Segoe UI\', Inter, sans-serif" font-size="11.5" fill="{t["muted"]}">{pct:.1f}%</text>\n'
            f'    <rect x="0" y="7" width="{bar_width + 10}" height="6" rx="3" fill="{t["bar_bg"]}"/>\n'
            f'    <rect x="0" y="7" width="{fill_w}" height="6" rx="3" fill="{color}"/>\n'
            f'  </g>'
        )

    if not lang_rows:
        lang_rows.append(
            f'  <text x="640" y="128" font-family="\'Segoe UI\', Inter, sans-serif" font-size="12.5" fill="{t["muted"]}">No public language data yet</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 278" width="920" height="278" role="img" aria-labelledby="stats-title-{mode}">
  <title id="stats-title-{mode}">GitHub Activity Overview for {username}</title>
  <rect x="1" y="1" width="918" height="276" rx="20" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>

  <!-- Header -->
  <text x="28" y="42" font-family="'Segoe UI', Inter, sans-serif" font-size="19" font-weight="700" fill="{t["title"]}">GitHub Activity Overview</text>
  <rect x="268" y="24" width="114" height="24" rx="12" fill="{t["pill_bg"]}"/>
  <text x="325" y="40" text-anchor="middle" font-family="'Segoe UI', Inter, sans-serif" font-size="11" font-weight="600" fill="{t["pill_text"]}">@{username}</text>
  <text x="892" y="40" text-anchor="end" font-family="'Segoe UI', Inter, sans-serif" font-size="11" fill="{t["muted"]}">Updated {fetched_at}</text>

  <!-- Left: 6 Metric Cards -->
{chr(10).join(metric_cards)}

  <!-- Right: Top Languages Panel -->
  <rect x="622" y="78" width="270" height="150" rx="14" fill="{t["card_bg"]}" stroke="{t["border"]}" stroke-width="1.2"/>
  <text x="640" y="96" font-family="'Segoe UI', Inter, sans-serif" font-size="12" font-weight="700" letter-spacing="0.4" fill="{t["muted"]}">TOP PUBLIC LANGUAGES</text>
{chr(10).join(lang_rows)}

  <!-- Footer Scope Note -->
  <text x="28" y="256" font-family="'Segoe UI', Inter, sans-serif" font-size="11" fill="{t["muted"]}">Scope: {scope_note} · Private repository details are never exposed.</text>
</svg>
"""
