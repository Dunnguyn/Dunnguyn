"""Generate Katy's Contribution Garden — 3D Isometric Contribution Calendar SVGs."""

from __future__ import annotations

from html import escape
from typing import Any

THEMES = {
    "light": {
        "bg": "#F8FAFC",
        "border": "#E5DCFA",
        "title": "#423850",
        "muted": "#72638E",
        "base": "#F1ECFA",
        "levels": {
            0: ("#EFEAF9", "#E2DAF4", "#D6CBEF"),  # top, left, right
            1: ("#D6CCFC", "#C2B4FA", "#AFA0F5"),
            2: ("#B9AAFA", "#A391F5", "#8F7CEB"),
            3: ("#76EACD", "#5CD9BA", "#48C4A6"),
            4: ("#F0B9D5", "#E49EC2", "#D485AE"),
        },
    },
    "dark": {
        "bg": "#171C32",
        "border": "#343D66",
        "title": "#F8FAFC",
        "muted": "#B3A9D1",
        "base": "#1E2440",
        "levels": {
            0: ("#252C4D", "#1E2440", "#191E36"),
            1: ("#564B8A", "#463C73", "#393061"),
            2: ("#8C7AE6", "#7462CC", "#5E4EB3"),
            3: ("#76EACD", "#54CFAF", "#3DB395"),
            4: ("#F0B9D5", "#D996B8", "#C2799E"),
        },
    },
}

LEVEL_HEIGHTS = {0: 4, 1: 12, 2: 22, 3: 34, 4: 48}


def _iso_prism(cx: float, cy: float, dx: float, dy: float, h: float, colors: tuple[str, str, str]) -> str:
    """Return an SVG group for a single 3D isometric prism."""
    top_c, left_c, right_c = colors
    # Top face (shifted up by h)
    t_top = (cx, cy - h - dy)
    t_right = (cx + dx, cy - h)
    t_bottom = (cx, cy - h + dy)
    t_left = (cx - dx, cy - h)

    # Bottom vertices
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
    """Render Katy's Contribution Garden 3D isometric SVG from real contribution weeks."""
    t = THEMES[mode]
    weeks = data.get("weeks", [])
    # Display up to the most recent 26 weeks (half-year) for crisp isometric readability
    recent_weeks = weeks[-26:] if len(weeks) > 26 else weeks
    total_contribs = int(data.get("total_contributions", 0))
    fetched_at = escape(str(data.get("fetched_at", "")))

    dx = 12.0
    dy = 6.5
    origin_x = 188.0
    origin_y = 148.0

    prisms: list[str] = []
    for w_idx, week in enumerate(recent_weeks):
        for d_idx, day in enumerate(week[:7]):
            lvl = max(0, min(4, int(day.get("level", 0))))
            h = LEVEL_HEIGHTS[lvl]
            # Isometric projection: weeks go down-right, days go down-left
            cx = origin_x + (w_idx - d_idx) * (dx + 1.4) + 120.0
            cy = origin_y + (w_idx + d_idx) * (dy + 0.8) - 42.0
            prisms.append("  " + _iso_prism(cx, cy, dx * 0.88, dy * 0.88, h, t["levels"][lvl]))

    legend_items = []
    for lvl in range(5):
        lx = 690 + lvl * 28
        color = t["levels"][lvl][0]
        legend_items.append(f'  <rect x="{lx}" y="30" width="18" height="12" rx="4" fill="{color}"/>')

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 340" width="920" height="340" role="img" aria-labelledby="garden-title-{mode}">
  <title id="garden-title-{mode}">Katy's Contribution Garden — 3D Isometric Contribution Calendar</title>
  <rect x="1" y="1" width="918" height="338" rx="20" fill="{t["bg"]}" stroke="{t["border"]}" stroke-width="1.5"/>

  <!-- Header -->
  <text x="28" y="40" font-family="'Segoe UI', Inter, sans-serif" font-size="19" font-weight="700" fill="{t["title"]}">Katy's Contribution Garden</text>
  <text x="28" y="60" font-family="'Segoe UI', Inter, sans-serif" font-size="12" fill="{t["muted"]}">3D isometric view of recent daily GitHub contributions ({total_contribs:,} total in the last 365 days)</text>

  <!-- Legend -->
  <text x="680" y="40" text-anchor="end" font-family="'Segoe UI', Inter, sans-serif" font-size="11" fill="{t["muted"]}">Less</text>
{chr(10).join(legend_items)}
  <text x="842" y="40" font-family="'Segoe UI', Inter, sans-serif" font-size="11" fill="{t["muted"]}">More</text>

  <!-- Isometric Voxels -->
{chr(10).join(prisms)}

  <!-- Footer -->
  <text x="28" y="320" font-family="'Segoe UI', Inter, sans-serif" font-size="11" fill="{t["muted"]}">Generated from real GitHub contribution data · Updated {fetched_at}</text>
</svg>
"""
