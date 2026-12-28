"""Generate Quiet Elegance (V2.0) 3D Isometric Contribution Calendar SVGs."""

from __future__ import annotations

from html import escape
from typing import Any

THEMES = {
    "light": {
        "bg": "#FAF8F5",
        "border": "#E7E2DC",
        "title": "#39363E",
        "muted": "#746E78",
        "levels": {
            0: ("#EFECE6", "#E5E0D8", "#DBD5CC"),
            1: ("#DDD7E7", "#CFC7DD", "#C2B8D3"),
            2: ("#C6D5CC", "#B4C7BC", "#A2B9AC"),
            3: ("#B29AA5", "#A28894", "#927683"),
            4: ("#5C5663", "#4A4550", "#39363E"),
        },
    },
    "dark": {
        "bg": "#17191F",
        "border": "#2C303C",
        "title": "#F1EFEB",
        "muted": "#B8B5BF",
        "levels": {
            0: ("#242730", "#1E2129", "#181A22"),
            1: ("#443F52", "#383445", "#2D2938"),
            2: ("#6F8779", "#5E7568", "#4F6458"),
            3: ("#A8C3B2", "#91AE9C", "#7C9987"),
            4: ("#C4B6D6", "#AE9EC4", "#9887B0"),
        },
    },
}

LEVEL_HEIGHTS = {0: 3, 1: 10, 2: 19, 3: 30, 4: 42}


def _iso_prism(cx: float, cy: float, dx: float, dy: float, h: float, colors: tuple[str, str, str]) -> str:
    top_c, left_c, right_c = colors
    t_top = (cx, cy - h - dy)
    t_right = (cx + dx, cy - h)
    t_bottom = (cx, cy - h + dy)
    t_left = (cx - dx, cy - h)

    b_right = (cx + dx, cy)
    b_bottom = (cx, cy + dy)
    b_left = (cx - dx, cy)

    top_pts = f"{t_top[0]:.1f},{t_top[1]:.1f} {t_right[0]:.1f},{t_right[1]:.1f} {t_bottom[0]:.1f},{t_bottom[1]:.1f} {t_left[0]:.1f},{t_left[1]:.1f}"
    left_pts = f"{t_left[0]:.1f},{t_left[1]:.1f} {t_bottom[0]:.1f},{t_bottom[1]:.1f} {b_bottom[0]:.1f},{b_bottom[1]:.1f} {b_left[0]:.1f},{b_left[1]:.1f}"
    right_pts = f"{t_bottom[0]:.1f},{t_bottom[1]:.1f} {t_right[0]:.1f},{t_right[1]:.1f} {b_right[0]:.1f},{b_right[1]:.1f} {b_bottom[0]:.1f},{b_bottom[1]:.1f}"

    return (
        f'<polygon points="{left_pts}" fill="{left_c}"/>'
        f'<polygon points="{right_pts}" fill="{right_c}"/>'
        f'<polygon points="{top_pts}" fill="{top_c}"/>'
    )


def render_3d_calendar_svg(data: dict[str, Any], mode: str = "light") -> str:
    """Render a refined, compact 3D isometric contribution calendar SVG."""
    t = THEMES[mode]
    weeks = data.get("weeks", [])
    recent_weeks = weeks[-26:] if len(weeks) > 26 else weeks
    total_contribs = int(data.get("total_contributions", 0))
    fetched_at = escape(str(data.get("fetched_at", "")))

    dx = 10.6
    dy = 5.6
    origin_x = 192.0
    origin_y = 114.0

    prisms: list[str] = []
    for w_idx, week in enumerate(recent_weeks):
        for d_idx, day in enumerate(week[:7]):
            lvl = max(0, min(4, int(day.get("level", 0))))
            h = LEVEL_HEIGHTS[lvl]
            cx = origin_x + (w_idx - d_idx) * (dx + 1.3) + 114.0
            cy = origin_y + (w_idx + d_idx) * (dy + 0.7) - 38.0
            prisms.append("  " + _iso_prism(cx, cy, dx * 0.88, dy * 0.88, h, t["levels"][lvl]))

    legend_items = []
    for lvl in range(5):
        lx = 674 + lvl * 24
        color = t["levels"][lvl][0]
        legend_items.append(f'  <rect x="{lx}" y="27" width="14" height="10" rx="2" fill="{color}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 880 310" width="880" height="310" role="img" aria-labelledby="garden-v2-title-{mode}">
  <title id="garden-v2-title-{mode}">3D Contribution Calendar — {total_contribs:,} contributions in the last 365 days</title>
  <rect x="0.75" y="0.75" width="878.5" height="308.5" rx="10" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>

  <!-- Header -->
  <text x="32" y="38" font-family="Georgia, 'Times New Roman', serif" font-size="17" font-weight="400" fill="{t["title"]}">3D Contribution Calendar</text>
  <text x="664" y="36" text-anchor="end" font-family="'Segoe UI', -apple-system, sans-serif" font-size="10.5" fill="{t["muted"]}">Less</text>
{chr(10).join(legend_items)}
  <text x="802" y="36" font-family="'Segoe UI', -apple-system, sans-serif" font-size="10.5" fill="{t["muted"]}">More</text>

  <!-- Isometric Plinth Base -->
  <polygon points="298,84 612,248 532,292 218,128" fill="{t["levels"][0][2]}" opacity="0.28"/>

  <!-- Isometric Voxels -->
{chr(10).join(prisms)}

  <!-- Footer -->
  <text x="32" y="292" font-family="'Segoe UI', -apple-system, sans-serif" font-size="10.5" fill="{t["muted"]}">{total_contribs:,} contributions in the last 365 days · Updated {fetched_at}</text>
</svg>
"""
