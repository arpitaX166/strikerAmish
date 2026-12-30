#!/usr/bin/env python3
"""Generate an animated snowy alpine mountain-range SVG from GitHub contributions.

Features:
- 12 sculpted snow-covered monthly peaks (height proportional to monthly contributions)
- Iconic Mount K2 pyramid profile for the year's highest peak (e.g., December)
- Full glowing white moon centered in the twilight sky with subtle craters
- Animated flying bats gliding across the moon & night sky
- 3-layer drifting snowfall (pure SVG SMIL, works natively in GitHub READMEs)
- Labeled X & Y axes + per-peak contribution counts & native <title> hover tooltips
- Multi-year output support (e.g., 2024, 2025, 2026, 2027...)
"""

import argparse
import json
import math
import os
import random
import urllib.request
from datetime import datetime


WIDTH = 920
HEIGHT = 336
LEFT_MARGIN = 62
RIGHT_MARGIN = 32
TOP_Y = 54
BASE_Y = 276
MAX_PEAK_H = 166.0


def fetch_calendar(username: str, token: str, year: int | None = None) -> dict:
    if year is not None:
        query = """
        query($login: String!, $from: DateTime!, $to: DateTime!) {
          user(login: $login) {
            contributionsCollection(from: $from, to: $to) {
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        variables = {
            "login": username,
            "from": f"{year}-01-01T00:00:00Z",
            "to": f"{year}-12-31T23:59:59Z",
        }
    else:
        query = """
        query($login: String!) {
          user(login: $login) {
            contributionsCollection {
              contributionCalendar {
                totalContributions
                weeks {
                  contributionDays {
                    date
                    contributionCount
                  }
                }
              }
            }
          }
        }
        """
        variables = {"login": username}

    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "generate-mountains-svg",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def aggregate_year_months(days: list[dict], year: int) -> list[dict]:
    """Always return all 12 months (Jan–Dec) for the requested calendar year."""
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    months = [{"month": i + 1, "label": names[i], "year": year, "count": 0} for i in range(12)]
    for d in days:
        try:
            dt = datetime.strptime(d["date"], "%Y-%m-%d")
        except ValueError:
            continue
        if dt.year == year:
            months[dt.month - 1]["count"] += d["contributionCount"]
    return months


def build_standard_mountain(
    cx: float, base_y: float, half_w: float, height: float, lean: float, snow_ratio: float, seed: int
) -> str:
    """Build a sculpted two-tone alpine peak with a realistic jagged snow cap."""
    rng = random.Random(seed)
    peak_x = cx + lean
    peak_y = base_y - height

    left_base_x = cx - half_w
    right_base_x = cx + half_w

    l_t = rng.uniform(0.52, 0.64)
    r_t = rng.uniform(0.50, 0.64)
    l_sx = peak_x + (left_base_x - peak_x) * l_t - rng.uniform(3, 10)
    l_sy = peak_y + (base_y - peak_y) * l_t + rng.uniform(-5, 6)
    r_sx = peak_x + (right_base_x - peak_x) * r_t + rng.uniform(3, 10)
    r_sy = peak_y + (base_y - peak_y) * r_t + rng.uniform(-5, 6)

    ridge_mid_x = peak_x + rng.uniform(-8, 7)
    ridge_mid_y = peak_y + height * 0.56
    ridge_bot_x = cx + rng.uniform(-11, 9)

    left_face = (
        f"M {peak_x:.1f} {peak_y:.1f} L {l_sx:.1f} {l_sy:.1f} "
        f"L {left_base_x:.1f} {base_y:.1f} L {ridge_bot_x:.1f} {base_y:.1f} "
        f"L {ridge_mid_x:.1f} {ridge_mid_y:.1f} Z"
    )
    right_face = (
        f"M {peak_x:.1f} {peak_y:.1f} L {r_sx:.1f} {r_sy:.1f} "
        f"L {right_base_x:.1f} {base_y:.1f} L {ridge_bot_x:.1f} {base_y:.1f} "
        f"L {ridge_mid_x:.1f} {ridge_mid_y:.1f} Z"
    )

    parts = [
        f'<path d="{left_face}" fill="url(#rockLight)"/>',
        f'<path d="{right_face}" fill="url(#rockDark)"/>',
    ]

    if snow_ratio > 0.08:
        sr = min(0.56, snow_ratio)
        sl_x = peak_x + (l_sx - peak_x) * (sr / l_t)
        sl_y = peak_y + (l_sy - peak_y) * (sr / l_t)
        sr_x = peak_x + (r_sx - peak_x) * (sr / r_t)
        sr_y = peak_y + (r_sy - peak_y) * (sr / r_t)
        sc_x = peak_x + (ridge_mid_x - peak_x) * min(0.95, sr / 0.56)
        sc_y = peak_y + (ridge_mid_y - peak_y) * min(0.95, sr / 0.56)

        lj1_x = sl_x + (sc_x - sl_x) * 0.42
        lj1_y = sl_y + (sc_y - sl_y) * 0.42 + rng.uniform(4, 11) * (height / 140.0)
        lj2_x = sl_x + (sc_x - sl_x) * 0.72
        lj2_y = sl_y + (sc_y - sl_y) * 0.72 - rng.uniform(2, 6) * (height / 140.0)

        rj1_x = sc_x + (sr_x - sc_x) * 0.34
        rj1_y = sc_y + (sr_y - sc_y) * 0.34 + rng.uniform(4, 10) * (height / 140.0)
        rj2_x = sc_x + (sr_x - sc_x) * 0.68
        rj2_y = sc_y + (sr_y - sc_y) * 0.68 - rng.uniform(2, 6) * (height / 140.0)

        snow_left = (
            f"M {peak_x:.1f} {peak_y:.1f} L {sl_x:.1f} {sl_y:.1f} "
            f"L {lj1_x:.1f} {lj1_y:.1f} L {lj2_x:.1f} {lj2_y:.1f} "
            f"L {sc_x:.1f} {sc_y:.1f} Z"
        )
        snow_right = (
            f"M {peak_x:.1f} {peak_y:.1f} L {sc_x:.1f} {sc_y:.1f} "
            f"L {rj1_x:.1f} {rj1_y:.1f} L {rj2_x:.1f} {rj2_y:.1f} "
            f"L {sr_x:.1f} {sr_y:.1f} Z"
        )
        parts.append(f'<path d="{snow_left}" fill="url(#snowLight)"/>')
        parts.append(f'<path d="{snow_right}" fill="url(#snowShade)"/>')

    parts.append(
        f'<path d="M {l_sx:.1f} {l_sy:.1f} L {peak_x:.1f} {peak_y:.1f}" '
        f'fill="none" stroke="#fff7ed" stroke-width="0.9" stroke-opacity="0.42"/>'
    )
    return "\n      ".join(parts)


def build_k2_mountain(cx: float, base_y: float, half_w: float, height: float) -> str:
    """Sculpt an iconic Mount K2 pyramid peak with steep faces, shoulder & rock ribs."""
    # Asymmetric dramatic K2 pyramid: razor summit, steep right Abruzzi ridge, sculpted left shoulder
    px = cx + 2
    py = base_y - height

    lx0 = cx - half_w * 1.16
    rx0 = cx + half_w * 0.96

    # Left profile: steep upper headwall -> dramatic snow shoulder -> sweeping buttress
    l_hw_x, l_hw_y = px - half_w * 0.22, py + height * 0.26
    l_sh_x, l_sh_y = px - half_w * 0.44, py + height * 0.42
    l_bt_x, l_bt_y = px - half_w * 0.78, py + height * 0.68

    # Right profile: steep sharp pyramid ridge (Abruzzi Spur)
    r_hw_x, r_hw_y = px + half_w * 0.20, py + height * 0.28
    r_sp_x, r_sp_y = px + half_w * 0.50, py + height * 0.58
    r_bt_x, r_bt_y = px + half_w * 0.76, py + height * 0.76

    # Central spine ridge
    sp1_x, sp1_y = px - 3, py + height * 0.30
    sp2_x, sp2_y = px + 6, py + height * 0.60
    sp3_x, sp3_y = cx - 4, base_y

    # Lit left face & shadowed right face
    left_face = (
        f"M {px:.1f} {py:.1f} L {l_hw_x:.1f} {l_hw_y:.1f} L {l_sh_x:.1f} {l_sh_y:.1f} "
        f"L {l_bt_x:.1f} {l_bt_y:.1f} L {lx0:.1f} {base_y:.1f} L {sp3_x:.1f} {base_y:.1f} "
        f"L {sp2_x:.1f} {sp2_y:.1f} L {sp1_x:.1f} {sp1_y:.1f} Z"
    )
    right_face = (
        f"M {px:.1f} {py:.1f} L {r_hw_x:.1f} {r_hw_y:.1f} L {r_sp_x:.1f} {r_sp_y:.1f} "
        f"L {r_bt_x:.1f} {r_bt_y:.1f} L {rx0:.1f} {base_y:.1f} L {sp3_x:.1f} {base_y:.1f} "
        f"L {sp2_x:.1f} {sp2_y:.1f} L {sp1_x:.1f} {sp1_y:.1f} Z"
    )

    # Heavy glaciated K2 snow fields draped down the upper pyramid and left shoulder
    snow_left = (
        f"M {px:.1f} {py:.1f} L {l_hw_x:.1f} {l_hw_y:.1f} L {l_sh_x:.1f} {l_sh_y:.1f} "
        f"L {l_sh_x + 12:.1f} {l_sh_y + height * 0.12:.1f} "
        f"L {px - half_w * 0.24:.1f} {py + height * 0.44:.1f} "
        f"L {px - half_w * 0.16:.1f} {py + height * 0.54:.1f} "
        f"L {sp2_x - 2:.1f} {sp2_y - height * 0.08:.1f} "
        f"L {sp1_x:.1f} {sp1_y:.1f} Z"
    )
    snow_right = (
        f"M {px:.1f} {py:.1f} L {sp1_x:.1f} {sp1_y:.1f} "
        f"L {sp2_x - 2:.1f} {sp2_y - height * 0.08:.1f} "
        f"L {px + half_w * 0.16:.1f} {py + height * 0.44:.1f} "
        f"L {px + half_w * 0.22:.1f} {py + height * 0.36:.1f} "
        f"L {r_hw_x + 4:.1f} {r_hw_y + height * 0.08:.1f} "
        f"L {r_hw_x:.1f} {r_hw_y:.1f} Z"
    )

    # Iconic dark granite rock rib cutting through the K2 snow face (bottleneck/serac look)
    rock_rib_l = (
        f"M {px - 8:.1f} {py + height * 0.19:.1f} "
        f"L {px - half_w * 0.25:.1f} {py + height * 0.45:.1f} "
        f"L {px - half_w * 0.18:.1f} {py + height * 0.47:.1f} "
        f"L {px - 5:.1f} {py + height * 0.23:.1f} Z"
    )
    rock_rib_r = (
        f"M {px + 5:.1f} {py + height * 0.22:.1f} "
        f"L {px + half_w * 0.26:.1f} {py + height * 0.56:.1f} "
        f"L {px + half_w * 0.19:.1f} {py + height * 0.55:.1f} "
        f"L {px + 2:.1f} {py + height * 0.27:.1f} Z"
    )

    # Small sunlit snow streaks along the lower slopes
    streak_l = (
        f"M {l_sh_x:.1f} {l_sh_y:.1f} "
        f"L {l_bt_x + 12:.1f} {l_bt_y + 12:.1f} "
        f"L {l_bt_x + 22:.1f} {l_bt_y + 4:.1f} Z"
    )

    return "\n      ".join([
        f'<path d="{left_face}" fill="url(#k2RockLight)"/>',
        f'<path d="{right_face}" fill="url(#k2RockDark)"/>',
        f'<path d="{snow_left}" fill="url(#snowLight)"/>',
        f'<path d="{snow_right}" fill="url(#snowShade)"/>',
        f'<path d="{rock_rib_l}" fill="#2b2042" opacity="0.88"/>',
        f'<path d="{rock_rib_r}" fill="#171128" opacity="0.90"/>',
        f'<path d="{streak_l}" fill="#cbd5e1" opacity="0.32"/>',
        # Razor moonlit summit ridge
        f'<path d="M {l_sh_x:.1f} {l_sh_y:.1f} L {l_hw_x:.1f} {l_hw_y:.1f} L {px:.1f} {py:.1f} L {r_hw_x:.1f} {r_hw_y:.1f}" '
        f'fill="none" stroke="#ffffff" stroke-width="1.2" stroke-opacity="0.65"/>',
    ])


def build_bats() -> str:
    """Create animated silhouettes of bats gliding across the full white moon & sky."""
    # (start_x, start_y, scale, dur, delay, flap_dur)
    bats = [
        (330, 82, 0.72, 16.0, -2.0, 0.42),
        (385, 62, 0.90, 19.0, -8.5, 0.36),
        (420, 96, 0.60, 14.5, -5.0, 0.46),
        (510, 74, 0.78, 21.0, -13.0, 0.39),
        (600, 108, 0.56, 17.5, -1.0, 0.44),
    ]
    parts = []
    for i, (sx, sy, sc, dur, delay, fdur) in enumerate(bats):
        # Two wing-pose paths for smooth SMIL flapping
        wings_up = "M 0 0 Q -4 -7 -12 -6 Q -8 -1 -4 1 L 0 2 L 4 1 Q 8 -1 12 -6 Q 4 -7 0 0 Z"
        wings_down = "M 0 0 Q -5 1 -12 5 Q -7 3 -4 2 L 0 3 L 4 2 Q 7 3 12 5 Q 5 1 0 0 Z"
        dx = 160 if i % 2 == 0 else -160
        dy = -12 if i % 2 == 0 else 8
        parts.append(
            f'<g opacity="0.88">'
            f'<animateTransform attributeName="transform" type="translate" '
            f'values="{sx - dx * 0.6:.1f},{sy + 10:.1f}; {sx:.1f},{sy + dy:.1f}; {sx + dx * 0.8:.1f},{sy - 8:.1f}" '
            f'dur="{dur:.1f}s" begin="{delay:.1f}s" repeatCount="indefinite"/>'
            f'<g transform="scale({sc})">'
            f'<path fill="#0b0d1b" stroke="#0b0d1b" stroke-width="0.4" d="{wings_up}">'
            f'<animate attributeName="d" values="{wings_up};{wings_down};{wings_up}" '
            f'dur="{fdur:.2f}s" begin="{delay:.1f}s" repeatCount="indefinite"/>'
            f'</path>'
            f'</g></g>'
        )
    return "\n    ".join(parts)


def build_snowfall(seed: int = 2026) -> str:
    """Create 3 depth layers of smoothly falling, gently swaying snowflakes."""
    rng = random.Random(seed)
    flakes = []
    layers = [
        (32, 0.7, 1.2, 11.0, 17.0, 0.25, 0.48, 10),
        (26, 1.2, 1.9, 7.5, 11.5, 0.45, 0.72, 18),
        (14, 2.0, 2.7, 5.2, 7.8, 0.60, 0.86, 24),
    ]
    for count, r_min, r_max, d_min, d_max, op_min, op_max, sway in layers:
        for _ in range(count):
            x = rng.uniform(LEFT_MARGIN, WIDTH - RIGHT_MARGIN)
            r = rng.uniform(r_min, r_max)
            dur = rng.uniform(d_min, d_max)
            delay = -rng.uniform(0, dur)
            op = rng.uniform(op_min, op_max)
            drift = rng.choice([-1, 1]) * rng.uniform(sway * 0.5, sway)
            col = rng.choice(["#ffffff", "#f1f5f9", "#e2d9f3"])
            flakes.append(
                f'<circle cx="{x:.1f}" cy="-10" r="{r:.2f}" fill="{col}" opacity="{op:.2f}">'
                f'<animate attributeName="cy" values="-10;{BASE_Y + 6}" dur="{dur:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="cx" values="{x:.1f};{x + drift:.1f};{x - drift * 0.4:.1f};{x + drift * 0.6:.1f}" dur="{dur:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;{op:.2f};{op:.2f};0" keyTimes="0;0.1;0.88;1" dur="{dur:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'</circle>'
            )
    return "\n    ".join(flakes)


def nice_ticks(max_val: int) -> list[int]:
    if max_val <= 10:
        return [0, 5, 10]
    if max_val <= 30:
        return [0, 10, 20, 30]
    step = math.ceil((max_val / 3.0) / 10.0) * 10
    return [0, step, step * 2, step * 3]


def generate_svg(cal_data: dict, username: str, year: int) -> str:
    cal = cal_data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    months = aggregate_year_months(days, year)
    total = sum(m["count"] for m in months)

    raw_max = max((m["count"] for m in months), default=0)
    ticks = nice_ticks(raw_max)
    scale_max = max(1, ticks[-1])
    peak_month = max(months, key=lambda m: m["count"])

    # Current streak (only meaningful for current calendar year)
    streak = 0
    if year == datetime.utcnow().year:
        for d in reversed(days):
            if d["contributionCount"] > 0:
                streak += 1
            elif streak == 0:
                continue
            else:
                break

    # Subtle distant misty back-range silhouettes
    back_pts = [
        (LEFT_MARGIN - 8, BASE_Y), (LEFT_MARGIN - 8, 224), (118, 188), (186, 206),
        (258, 168), (330, 198), (402, 162), (468, 190), (542, 158), (618, 186),
        (692, 152), (766, 184), (838, 164), (WIDTH - RIGHT_MARGIN + 8, 198),
        (WIDTH - RIGHT_MARGIN + 8, BASE_Y),
    ]
    back_d = "M " + " L ".join(f"{x} {y}" for x, y in back_pts) + " Z"

    # Y-axis horizontal guide lines & tick labels
    axis_svg = []
    for t in ticks:
        ratio = t / scale_max
        y = BASE_Y - (ratio ** 0.78) * MAX_PEAK_H if t > 0 else BASE_Y
        if t > 0:
            axis_svg.append(
                f'<line x1="{LEFT_MARGIN}" y1="{y:.1f}" x2="{WIDTH - RIGHT_MARGIN}" y2="{y:.1f}" '
                f'stroke="#a78bfa" stroke-width="0.6" stroke-dasharray="3 5" stroke-opacity="0.22"/>'
            )
        axis_svg.append(
            f'<text x="{LEFT_MARGIN - 10}" y="{y + 3.5:.1f}" text-anchor="end" '
            f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
            f'font-size="10" fill="#94a3b8">{t}</text>'
        )

    # Vertical Y-axis spine + rotated label
    axis_svg.append(
        f'<line x1="{LEFT_MARGIN}" y1="{BASE_Y - MAX_PEAK_H - 14:.1f}" x2="{LEFT_MARGIN}" y2="{BASE_Y}" '
        f'stroke="#4c3575" stroke-width="1" stroke-opacity="0.7"/>'
    )
    axis_svg.append(
        f'<text x="18" y="{BASE_Y - MAX_PEAK_H / 2:.1f}" text-anchor="middle" '
        f'transform="rotate(-90 18 {BASE_Y - MAX_PEAK_H / 2:.1f})" '
        f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
        f'font-size="10" font-weight="600" letter-spacing="0.8" fill="#b4a7c7">CONTRIBUTIONS</text>'
    )

    # 12 monthly mountains spaced evenly between LEFT_MARGIN and WIDTH - RIGHT_MARGIN
    usable_w = WIDTH - LEFT_MARGIN - RIGHT_MARGIN
    pad_in = 32.0
    step = (usable_w - 2 * pad_in) / 11.0

    # Determine which month gets the iconic K2 sculpture (Dec if it's the highest or tied, else highest active month)
    k2_idx = 11 if months[11]["count"] >= raw_max and raw_max > 0 else peak_month["month"] - 1

    mtn_specs = []
    for i, m in enumerate(months):
        cx = LEFT_MARGIN + pad_in + i * step
        c = m["count"]
        ratio = (c / scale_max) if scale_max > 0 else 0
        height = 18.0 + (ratio ** 0.78) * MAX_PEAK_H if c > 0 else 14.0
        half_w = 40.0 + (ratio ** 0.5) * 32.0 if i != k2_idx else 56.0 + (ratio ** 0.5) * 28.0
        lean = -5.0 if i % 2 == 0 else 5.0
        snow_ratio = 0.24 + ratio * 0.28 if c > 0 else 0.10
        mtn_specs.append({
            "index": i,
            "cx": cx,
            "count": c,
            "label": m["label"],
            "year": year,
            "height": height,
            "half_w": half_w,
            "lean": lean,
            "snow_ratio": snow_ratio,
            "is_k2": (i == k2_idx and c > 0),
        })

    # Draw taller mountains first so foreground smaller peaks stay readable
    draw_order = sorted(mtn_specs, key=lambda s: s["height"], reverse=True)
    mountains_svg = []
    for s in draw_order:
        title_txt = f"{s['label']} {s['year']}: {s['count']} contribution{'s' if s['count'] != 1 else ''}"
        if s["is_k2"]:
            body = build_k2_mountain(s["cx"], BASE_Y, s["half_w"], s["height"])
            title_txt += " (Mount K2 Peak)"
        else:
            body = build_standard_mountain(
                s["cx"], BASE_Y, s["half_w"], s["height"], s["lean"], s["snow_ratio"], seed=100 + s["index"] * 17
            )
        mountains_svg.append(f'<g>\n      <title>{title_txt}</title>\n      {body}\n    </g>')

    # Per-month count labels directly above each active peak (visible even on GitHub!)
    peak_labels_svg = []
    for s in mtn_specs:
        if s["count"] <= 0:
            continue
        px = s["cx"] + (2 if s["is_k2"] else s["lean"])
        py = BASE_Y - s["height"]
        if s["is_k2"]:
            peak_labels_svg.append(
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="8" fill="#ffffff" opacity="0.24">'
                f'<animate attributeName="r" values="5;11;5" dur="3.4s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0.34;0.08;0.34" dur="3.4s" repeatCount="indefinite"/>'
                f'</circle>'
                f'<circle cx="{px:.1f}" cy="{py:.1f}" r="2.5" fill="#fff7ed"/>'
                f'<text x="{px:.1f}" y="{max(TOP_Y + 6, py - 11):.1f}" text-anchor="middle" '
                f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
                f'font-size="11" font-weight="700" fill="#fde68a">K2 · {s["count"]}</text>'
            )
        else:
            peak_labels_svg.append(
                f'<text x="{px:.1f}" y="{py - 6:.1f}" text-anchor="middle" '
                f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
                f'font-size="9.5" font-weight="600" fill="#e2d9f3" opacity="0.9">{s["count"]}</text>'
            )

    # X-axis month labels + axis caption
    x_labels = []
    for s in mtn_specs:
        is_peak = s["is_k2"]
        col = "#fde68a" if is_peak else "#b4a7c7"
        fw = "700" if is_peak else "500"
        x_labels.append(
            f'<text x="{s["cx"]:.1f}" y="{BASE_Y + 20}" text-anchor="middle" '
            f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
            f'font-size="10.5" font-weight="{fw}" fill="{col}">{s["label"]}</text>'
        )
    x_labels.append(
        f'<text x="{LEFT_MARGIN + usable_w / 2:.1f}" y="{BASE_Y + 42}" text-anchor="middle" '
        f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
        f'font-size="10" font-weight="600" letter-spacing="0.8" fill="#94a3b8">MONTHS — {year}</text>'
    )

    # Stars across the sky (avoiding center moon area)
    star_seeds = [
        (92, 74, 1.1, "#fde68a", 0.80, "4.2s"),
        (164, 48, 0.9, "#fff7ed", 0.62, "3.4s"),
        (238, 86, 1.2, "#a78bfa", 0.78, "5.1s"),
        (308, 36, 0.9, "#fff7ed", 0.55, "3.1s"),
        (360, 108, 0.8, "#e2d9f3", 0.58, "4.6s"),
        (554, 42, 1.0, "#e2d9f3", 0.68, "3.9s"),
        (618, 84, 1.2, "#fde68a", 0.80, "3.6s"),
        (686, 46, 0.9, "#fff7ed", 0.64, "4.8s"),
        (742, 78, 1.0, "#a78bfa", 0.70, "4.4s"),
        (806, 38, 1.1, "#fff7ed", 0.75, "5.0s"),
        (868, 72, 0.9, "#e2d9f3", 0.60, "3.7s"),
    ]
    stars_svg = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{scol}" opacity="{sop}">'
        f'<animate attributeName="opacity" values="{sop};{max(0.15, sop - 0.45):.2f};{sop}" dur="{dur}" repeatCount="indefinite"/>'
        f'</circle>'
        for sx, sy, sr, scol, sop, dur in star_seeds
    )

    moon_cx = LEFT_MARGIN + usable_w / 2
    moon_cy = 72
    # Clean Header
    subtitle = (
        f"{total} contributions in {year} · {streak}-day streak"
        if streak > 0
        else f"{total} contributions in {year}"
    )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="100%" role="img" aria-label="{username}'s {year} Snowy Contribution Mountain Range">
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#070a16"/>
      <stop offset="50%" stop-color="#15122b"/>
      <stop offset="100%" stop-color="#2c1d45"/>
    </linearGradient>
    <radialGradient id="fullMoonHalo" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#ffffff" stop-opacity="0.45"/>
      <stop offset="35%" stop-color="#e2d9f3" stop-opacity="0.16"/>
      <stop offset="70%" stop-color="#a78bfa" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0b0d1b" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="fullMoonBody" cx="42%" cy="38%" r="60%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="70%" stop-color="#f1f5f9"/>
      <stop offset="100%" stop-color="#cbd5e1"/>
    </radialGradient>
    <linearGradient id="rockLight" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#433261"/>
      <stop offset="100%" stop-color="#1e1733"/>
    </linearGradient>
    <linearGradient id="rockDark" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#231936"/>
      <stop offset="100%" stop-color="#0f0c1f"/>
    </linearGradient>
    <linearGradient id="k2RockLight" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#533f75"/>
      <stop offset="100%" stop-color="#1f1636"/>
    </linearGradient>
    <linearGradient id="k2RockDark" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#271c3d"/>
      <stop offset="100%" stop-color="#0d0a1a"/>
    </linearGradient>
    <linearGradient id="snowLight" x1="0" y1="0" x2="0.4" y2="1">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="68%" stop-color="#eef2ff"/>
      <stop offset="100%" stop-color="#cbd5e1"/>
    </linearGradient>
    <linearGradient id="snowShade" x1="0" y1="0" x2="0.6" y2="1">
      <stop offset="0%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#7c7399"/>
    </linearGradient>
    <linearGradient id="mistGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#e2d9f3" stop-opacity="0"/>
      <stop offset="72%" stop-color="#c4b5fd" stop-opacity="0.09"/>
      <stop offset="100%" stop-color="#0b0d1b" stop-opacity="0.62"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" ry="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Twilight Sky -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="url(#skyGrad)"/>

    <!-- Stars -->
    {stars_svg}

    <!-- Centered Full White Moon with Soft Halo & Craters -->
    <circle cx="{moon_cx:.1f}" cy="{moon_cy}" r="96" fill="url(#fullMoonHalo)"/>
    <circle cx="{moon_cx:.1f}" cy="{moon_cy}" r="31" fill="url(#fullMoonBody)"/>
    <circle cx="{moon_cx - 9:.1f}" cy="{moon_cy - 6}" r="5.5" fill="#cbd5e1" opacity="0.38"/>
    <circle cx="{moon_cx + 10:.1f}" cy="{moon_cy + 8}" r="4.2" fill="#cbd5e1" opacity="0.32"/>
    <circle cx="{moon_cx + 6:.1f}" cy="{moon_cy - 12}" r="3.0" fill="#cbd5e1" opacity="0.28"/>

    <!-- Flying Bats across the Moon & Night Sky -->
    {build_bats()}

    <!-- Altitude Gridlines & Y-Axis -->
    {"".join(axis_svg)}

    <!-- Distant Misty Alpine Backdrop -->
    <path d="{back_d}" fill="#1b1533" opacity="0.66"/>

    <!-- 12 Sculpted Snow-Covered Monthly Mountains (Highest = Mount K2) -->
    {"".join(mountains_svg)}

    <!-- Drifting Valley Mist -->
    <rect x="{LEFT_MARGIN}" y="218" width="{usable_w}" height="{BASE_Y - 218}" fill="url(#mistGrad)"/>

    <!-- Active Month Counts & K2 Summit Beacon -->
    {"".join(peak_labels_svg)}

    <!-- Dynamic Falling Snowfall -->
    {build_snowfall(seed=2026 + year)}

    <!-- Ground Snowbank & X-Axis Labels -->
    <rect x="0" y="{BASE_Y}" width="{WIDTH}" height="{HEIGHT - BASE_Y}" fill="#0b0d1b"/>
    <path d="M {LEFT_MARGIN} {BASE_Y} Q 280 {BASE_Y - 4} 480 {BASE_Y} T {WIDTH - RIGHT_MARGIN} {BASE_Y} L {WIDTH - RIGHT_MARGIN} {BASE_Y + 3} L {LEFT_MARGIN} {BASE_Y + 3} Z" fill="#cbd5e1" opacity="0.22"/>
    <line x1="{LEFT_MARGIN}" y1="{BASE_Y}" x2="{WIDTH - RIGHT_MARGIN}" y2="{BASE_Y}" stroke="#4c3575" stroke-width="1"/>
    {"".join(x_labels)}

    <!-- Clean Header -->
    <text x="{LEFT_MARGIN}" y="30" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="16" font-weight="700" fill="#fde68a">Alpine Contributions · {year}</text>
    <text x="{LEFT_MARGIN}" y="47" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="11.2" fill="#e2d9f3" opacity="0.86">{subtitle}</text>
  </g>

  <!-- Card Border -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" ry="12" fill="none" stroke="#312046" stroke-width="1.2"/>
</svg>
"""
    return svg


def render_readme_block(username: str, current_year: int, start_year: int) -> str:
    """Build the inline README block (current year visible + in-place <details> toggles for past years)."""
    base = f"https://raw.githubusercontent.com/{username}/{username}/stats-cache"
    lines = [
        "<!-- ALPINE-YEARS-START -->",
        '<div align="center">',
        f'  <img src="{base}/contribution-mountains.svg" width="100%" alt="{current_year} Contribution Mountain Range" />',
        "</div>",
    ]
    past_years = list(range(current_year - 1, start_year - 1, -1))
    if past_years:
        lines.append("")
        for yr in past_years:
            lines.extend([
                "<details>",
                f"  <summary><strong>🏔️ {yr}</strong></summary>",
                "  <br>",
                '  <div align="center">',
                f'    <img src="{base}/contribution-mountains-{yr}.svg" width="100%" alt="{yr} Contribution Mountain Range" />',
                "  </div>",
                "</details>",
            ])
    lines.append("<!-- ALPINE-YEARS-END -->")
    return "\n".join(lines)


def update_readme_years(readme_path: str, username: str, current_year: int, start_year: int) -> bool:
    """Replace the block between ALPINE-YEARS markers if changed. Returns True if file updated."""
    with open(readme_path, "r", encoding="utf-8") as f:
        text = f.read()
    start_marker = "<!-- ALPINE-YEARS-START -->"
    end_marker = "<!-- ALPINE-YEARS-END -->"
    if start_marker not in text or end_marker not in text:
        return False
    s_idx = text.index(start_marker)
    e_idx = text.index(end_marker) + len(end_marker)
    new_block = render_readme_block(username, current_year, start_year)
    updated = text[:s_idx] + new_block + text[e_idx:]
    if updated == text:
        return False
    with open(readme_path, "w", encoding="utf-8") as f:
        f.write(updated)
    return True


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "strikerAmish"))
    parser.add_argument("--year", type=int, default=None, help="Calendar year to render (defaults to current year)")
    parser.add_argument("--start-year", type=int, default=2024, help="First year for --all-years")
    parser.add_argument("--all-years", action="store_true", help="Generate SVGs for every year from --start-year through current year")
    parser.add_argument("--update-readme", default=None, help="Path to README.md to auto-update year toggles between markers")
    parser.add_argument("--input", help="Optional local GraphQL JSON file instead of API fetch")
    parser.add_argument("--output", default="contribution-mountains.svg")
    parser.add_argument("--out-dir", default=".")
    args = parser.parse_args()

    if args.input:
        year = args.year or datetime.utcnow().year
        with open(args.input, "r", encoding="utf-8") as f:
            cal_data = json.load(f)
        svg = generate_svg(cal_data, args.username, year)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"Wrote {args.output} ({len(svg)} bytes)")
        return

    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required when --input is not provided.")

    current_year = datetime.utcnow().year
    if args.all_years:
        os.makedirs(args.out_dir, exist_ok=True)
        for yr in range(args.start_year, current_year + 1):
            cal_data = fetch_calendar(args.username, token, year=yr)
            svg = generate_svg(cal_data, args.username, yr)
            ypath = os.path.join(args.out_dir, f"contribution-mountains-{yr}.svg")
            with open(ypath, "w", encoding="utf-8") as f:
                f.write(svg)
            print(f"Wrote {ypath} ({len(svg)} bytes)")
            if yr == current_year:
                latest_path = os.path.join(args.out_dir, "contribution-mountains.svg")
                with open(latest_path, "w", encoding="utf-8") as f:
                    f.write(svg)
                print(f"Wrote {latest_path} ({len(svg)} bytes)")
        if args.update_readme:
            changed = update_readme_years(args.update_readme, args.username, current_year, args.start_year)
            print(f"README year toggles updated: {changed}")
    else:
        yr = args.year or current_year
        cal_data = fetch_calendar(args.username, token, year=yr)
        svg = generate_svg(cal_data, args.username, yr)
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(svg)
        print(f"Wrote {args.output} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
