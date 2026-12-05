#!/usr/bin/env python3
"""Generate an animated isometric 3D Contribution City SVG from live GitHub contributions."""

from __future__ import annotations

import datetime as dt
import os
import re
import sys
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "ANMOLGOLA")
OUTPUT_PATH = Path(__file__).resolve().parent.parent / "assets" / "contribution-city.svg"

# Isometric projection parameters (1000 x 470 canvas)
WIDTH = 1000
HEIGHT = 470
ORIGIN_X = 398.0
ORIGIN_Y = 132.0
STEP_COL_X = 10.2
STEP_COL_Y = 5.1
STEP_ROW_X = -10.2
STEP_ROW_Y = 5.1
TILE_SCALE = 0.86  # Leaves subtle grid spacing between tiles
MAX_TOWER_H = 116.0

# Cosmic Engineer palette tiers: (top, left, right)
PALETTE = {
    0: ("#0E1A36", "#091227", "#070D1E"),
    1: ("#38BDF8", "#2563EB", "#1E40AF"),
    2: ("#67E8F9", "#06B6D4", "#0E7490"),
    3: ("#A5F3FC", "#22D3EE", "#0891B2"),
    4: ("#F0FDFA", "#67E8F9", "#06B6D4"),
}


def fetch_contributions(username: str) -> list[tuple[dt.date, int, int]]:
    """Fetch 365+ days of (date, count, level) directly from GitHub's contribution calendar."""
    url = f"https://github.com/users/{username}/contributions"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (CosmicEngineerSVG/1.0)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        html = resp.read().decode("utf-8", errors="replace")

    # Map tooltip id -> numeric count
    counts_by_id: dict[str, int] = {}
    for m in re.finditer(r'<tool-tip[^>]*for="([^"]+)"[^>]*>([^<]+)</tool-tip>', html):
        cid, text = m.group(1), m.group(2).strip()
        num_match = re.match(r"^(\d[\d,]*)\s+contribution", text)
        counts_by_id[cid] = int(num_match.group(1).replace(",", "")) if num_match else 0

    # Parse every <td ... class="ContributionCalendar-day">
    days: list[tuple[dt.date, int, int]] = []
    for td in re.finditer(r"<td\b[^>]*data-date=\"(\d{4}-\d{2}-\d{2})\"[^>]*>", html):
        tag = td.group(0)
        date_str = td.group(1)
        id_m = re.search(r'id="([^"]+)"', tag)
        lvl_m = re.search(r'data-level="(\d)"', tag)
        cid = id_m.group(1) if id_m else ""
        level = int(lvl_m.group(1)) if lvl_m else 0
        count = counts_by_id.get(cid, 0)
        days.append((dt.date.fromisoformat(date_str), count, level))

    days.sort(key=lambda x: x[0])
    return days


def iso_point(col: float, row: float, z: float = 0.0) -> tuple[float, float]:
    x = ORIGIN_X + col * STEP_COL_X + row * STEP_ROW_X
    y = ORIGIN_Y + col * STEP_COL_Y + row * STEP_ROW_Y - z
    return x, y


def fmt_pts(pts: list[tuple[float, float]]) -> str:
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def build_prism_polygons(
    col: int, row: int, height: float, colors: tuple[str, str, str], stroke: str = ""
) -> str:
    """Return 3 isometric polygon faces (left, right, top) for a prism at (col, row)."""
    pad = (1.0 - TILE_SCALE) / 2.0
    c0, c1 = col + pad, col + 1.0 - pad
    r0, r1 = row + pad, row + 1.0 - pad

    # Base corners (north, east, south, west in iso diamond)
    b_n = iso_point(c0, r0, 0.0)
    b_e = iso_point(c1, r0, 0.0)
    b_s = iso_point(c1, r1, 0.0)
    b_w = iso_point(c0, r1, 0.0)

    # Top corners
    t_n = iso_point(c0, r0, height)
    t_e = iso_point(c1, r0, height)
    t_s = iso_point(c1, r1, height)
    t_w = iso_point(c0, r1, height)

    top_c, left_c, right_c = colors
    stroke_attr = f' stroke="{stroke}" stroke-width="0.45"' if stroke else ""

    # Left-front face (west -> south) and Right-front face (south -> east)
    left_face = f'<polygon points="{fmt_pts([t_w, t_s, b_s, b_w])}" fill="{left_c}"/>'
    right_face = f'<polygon points="{fmt_pts([t_s, t_e, b_e, b_s])}" fill="{right_c}"/>'
    top_face = f'<polygon points="{fmt_pts([t_n, t_e, t_s, t_w])}" fill="{top_c}"{stroke_attr}/>'
    return left_face + right_face + top_face


def generate_svg(username: str, days: list[tuple[dt.date, int, int]]) -> str:
    if not days:
        raise RuntimeError("No contribution data retrieved from GitHub.")

    total_contribs = sum(c for _, c, _ in days)
    active_days = sum(1 for _, c, _ in days if c > 0)
    busiest_day = max(c for _, c, _ in days)

    # Group days into week columns aligned to Sunday (weekday() == 6 -> row 0)
    start_date = days[0][0]
    start_row = (start_date.weekday() + 1) % 7  # Sun=0 .. Sat=6
    grid: list[tuple[int, int, int, int]] = []
    for d, count, level in days:
        delta = (d - start_date).days + start_row
        col = delta // 7
        row = delta % 7
        grid.append((col, row, count, level))

    num_cols = max(c for c, _, _, _ in grid) + 1
    # Sort back-to-front for clean 3D occlusion
    grid.sort(key=lambda item: (item[0], item[1]))

    # Platform base slab underneath the entire grid
    slab_top = [
        iso_point(-0.35, -0.35, -2.0),
        iso_point(num_cols + 0.35, -0.35, -2.0),
        iso_point(num_cols + 0.35, 7.35, -2.0),
        iso_point(-0.35, 7.35, -2.0),
    ]
    slab_bot = [
        iso_point(-0.35, -0.35, -10.0),
        iso_point(num_cols + 0.35, -0.35, -10.0),
        iso_point(num_cols + 0.35, 7.35, -10.0),
        iso_point(-0.35, 7.35, -10.0),
    ]
    platform_svg = (
        f'<polygon points="{fmt_pts([slab_top[3], slab_top[2], slab_bot[2], slab_bot[3]])}" fill="#09132B"/>'
        f'<polygon points="{fmt_pts([slab_top[2], slab_top[1], slab_bot[1], slab_bot[2]])}" fill="#060D1E"/>'
        f'<polygon points="{fmt_pts(slab_top)}" fill="#0A1530" stroke="#1E3A5F" stroke-width="0.9"/>'
    )

    tiles_svg: list[str] = []
    towers_svg: list[str] = []

    for col, row, count, level in grid:
        # Always draw subtle base grid tile
        tiles_svg.append(build_prism_polygons(col, row, 2.0, PALETTE[0], stroke="#1B3258"))

        if count > 0:
            ratio = count / max(busiest_day, 1)
            h = 8.0 + (ratio ** 0.78) * (MAX_TOWER_H - 8.0)
            tier = max(1, min(4, level if level > 0 else 1))
            if count == busiest_day and count >= 8:
                tier = 4

            # Anchor point at bottom center of tower for smooth upward scaleY rise
            ax, ay = iso_point(col + 0.5, row + 0.5, 0.0)
            delay = round((col / max(num_cols, 1)) * 3.6 + row * 0.06, 2)
            prism = build_prism_polygons(col, row, h, PALETTE[tier])
            towers_svg.append(
                f'<g class="tower" style="transform-origin:{ax:.1f}px {ay:.1f}px;animation-delay:{delay}s">{prism}</g>'
            )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" height="{HEIGHT}" role="img" aria-label="Contribution City for {username}: {total_contribs} contributions in the last year, {active_days} active days, busiest day {busiest_day}">
  <title>Contribution City — @{username}</title>
  <defs>
    <linearGradient id="cityBg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#050A19"/>
      <stop offset="52%" stop-color="#081126"/>
      <stop offset="100%" stop-color="#0C1B38"/>
    </linearGradient>

    <radialGradient id="cityAuraCyan" cx="72%" cy="62%" r="54%">
      <stop offset="0%" stop-color="#22D3EE" stop-opacity="0.18"/>
      <stop offset="55%" stop-color="#2563EB" stop-opacity="0.08"/>
      <stop offset="100%" stop-color="#050A19" stop-opacity="0"/>
    </radialGradient>

    <radialGradient id="cityAuraPurple" cx="18%" cy="22%" r="48%">
      <stop offset="0%" stop-color="#7C3AED" stop-opacity="0.22"/>
      <stop offset="100%" stop-color="#050A19" stop-opacity="0"/>
    </radialGradient>

    <linearGradient id="cityBorder" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#7C3AED" stop-opacity="0.7"/>
      <stop offset="50%" stop-color="#2563EB" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#22D3EE" stop-opacity="0.7"/>
    </linearGradient>

    <clipPath id="cityClip">
      <rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="18"/>
    </clipPath>

    <style>
      .tower {{
        animation: cityRise 10s cubic-bezier(0.22, 1, 0.36, 1) infinite;
      }}
      @keyframes cityRise {{
        0%   {{ transform: scaleY(0.12); opacity: 0.45; }}
        16%  {{ transform: scaleY(1.04); opacity: 1; }}
        24%  {{ transform: scaleY(1);    opacity: 1; }}
        82%  {{ transform: scaleY(1);    opacity: 1; }}
        92%  {{ transform: scaleY(0.92); opacity: 0.9; }}
        100% {{ transform: scaleY(0.12); opacity: 0.45; }}
      }}
    </style>
  </defs>

  <g clip-path="url(#cityClip)">
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#cityBg)"/>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#cityAuraPurple)"/>
    <rect width="{WIDTH}" height="{HEIGHT}" fill="url(#cityAuraCyan)"/>

    <!-- Sparse Ambient Stars -->
    <g fill="#F8FAFC" opacity="0.45">
      <circle cx="348" cy="46" r="1.1"/>
      <circle cx="492" cy="34" r="1.3" fill="#22D3EE"/>
      <circle cx="640" cy="52" r="1.0"/>
      <circle cx="786" cy="44" r="1.4" fill="#A78BFA"/>
      <circle cx="912" cy="72" r="1.2"/>
      <circle cx="948" cy="184" r="1.0"/>
      <circle cx="240" cy="356" r="1.1" fill="#22D3EE"/>
      <circle cx="412" cy="410" r="1.2"/>
    </g>

    <!-- HUD Corner Accents -->
    <g stroke="#22D3EE" stroke-opacity="0.5" stroke-width="1.3" fill="none">
      <path d="M 20 36 L 20 20 L 36 20"/>
      <path d="M 964 20 L 980 20 L 980 36"/>
      <path d="M 20 434 L 20 450 L 36 450"/>
      <path d="M 964 450 L 980 450 L 980 434"/>
    </g>

    <!-- Left Telemetry Metrics -->
    <g>
      <text x="48" y="68" font-family="'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace" font-size="12.5" font-weight="600" letter-spacing="2.6" fill="#22D3EE">CONTRIBUTION CITY</text>
      <text x="46" y="122" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif" font-size="52" font-weight="800" fill="#F8FAFC">{total_contribs:,}</text>
      <text x="48" y="148" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif" font-size="15.5" font-weight="500" fill="#94A3B8">contributions in the last year</text>

      <line x1="48" y1="170" x2="244" y2="170" stroke="#1E293B" stroke-width="1"/>

      <text x="48" y="200" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif" font-size="14.5" font-weight="600" fill="#67E8F9">{active_days} active days</text>
      <text x="48" y="226" font-family="'Segoe UI', -apple-system, BlinkMacSystemFont, 'Helvetica Neue', Arial, sans-serif" font-size="14.5" font-weight="600" fill="#A78BFA">Busiest day: {busiest_day}</text>

      <!-- Intensity Legend -->
      <g transform="translate(48 256)">
        <text x="0" y="11" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" fill="#64748B">LESS</text>
        <rect x="38" y="1" width="12" height="12" rx="3" fill="#0E1A36" stroke="#1E3A5F" stroke-width="0.8"/>
        <rect x="55" y="1" width="12" height="12" rx="3" fill="#2563EB"/>
        <rect x="72" y="1" width="12" height="12" rx="3" fill="#06B6D4"/>
        <rect x="89" y="1" width="12" height="12" rx="3" fill="#22D3EE"/>
        <rect x="106" y="1" width="12" height="12" rx="3" fill="#A5F3FC"/>
        <text x="126" y="11" font-family="'SFMono-Regular', Consolas, monospace" font-size="10.5" fill="#64748B">MORE</text>
      </g>
    </g>

    <!-- Isometric 3D Base Slab & Grid -->
    <g>{platform_svg}{''.join(tiles_svg)}</g>

    <!-- Animated 3D Contribution Towers -->
    <g>{''.join(towers_svg)}</g>

    <!-- Footer Metadata -->
    <text x="48" y="424" font-family="'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace" font-size="12.5" font-weight="600" fill="#22D3EE">@{username.lower()}</text>
    <text x="48" y="444" font-family="'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace" font-size="10.5" fill="#64748B">Every building is a day · taller means more contributions</text>
    <text x="952" y="444" text-anchor="end" font-family="'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace" font-size="10.5" fill="#64748B">COSMIC ENGINEER // LIVE TELEMETRY</text>
  </g>

  <rect x="1" y="1" width="{WIDTH - 2}" height="{HEIGHT - 2}" rx="18" fill="none" stroke="url(#cityBorder)" stroke-width="1.3"/>
</svg>
"""
    return svg


def main() -> int:
    days = fetch_contributions(USERNAME)
    svg = generate_svg(USERNAME, days)
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_PATH.write_text(svg, encoding="utf-8")
    total = sum(c for _, c, _ in days)
    active = sum(1 for _, c, _ in days if c > 0)
    peak = max(c for _, c, _ in days)
    print(f"Generated {OUTPUT_PATH} ({len(svg)} bytes) — {total} contribs, {active} active days, peak {peak}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
