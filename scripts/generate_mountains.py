#!/usr/bin/env python3
"""Generate an animated, snow-covered monthly alpine mountain-range SVG from GitHub contributions."""

import argparse
import json
import os
import random
import urllib.request
from collections import OrderedDict
from datetime import datetime


WIDTH = 900
HEIGHT = 310
BASE_Y = 266


def fetch_calendar(username: str, token: str) -> dict:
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
    payload = json.dumps({"query": query, "variables": {"login": username}}).encode("utf-8")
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


def aggregate_months(days: list[dict]) -> list[dict]:
    """Aggregate daily contributions into the last 12 calendar months."""
    buckets: OrderedDict[str, dict] = OrderedDict()
    for d in days:
        try:
            dt = datetime.strptime(d["date"], "%Y-%m-%d")
        except ValueError:
            continue
        key = dt.strftime("%Y-%m")
        if key not in buckets:
            buckets[key] = {"key": key, "label": dt.strftime("%b"), "year": dt.year, "count": 0}
        buckets[key]["count"] += d["contributionCount"]
    months = list(buckets.values())
    return months[-12:] if len(months) > 12 else months


def build_mountain(cx: float, base_y: float, half_w: float, height: float, lean: float, snow_ratio: float, seed: int) -> str:
    """Build a sculpted two-tone alpine peak with a realistic jagged snow cap."""
    rng = random.Random(seed)
    peak_x = cx + lean
    peak_y = base_y - height

    left_base_x = cx - half_w
    right_base_x = cx + half_w

    # Gentle natural ridge shoulders so mountains feel organic, not stiff triangles
    l_shoulder_t = rng.uniform(0.52, 0.64)
    r_shoulder_t = rng.uniform(0.50, 0.64)
    l_sx = peak_x + (left_base_x - peak_x) * l_shoulder_t - rng.uniform(4, 14)
    l_sy = peak_y + (base_y - peak_y) * l_shoulder_t + rng.uniform(-6, 8)
    r_sx = peak_x + (right_base_x - peak_x) * r_shoulder_t + rng.uniform(4, 14)
    r_sy = peak_y + (base_y - peak_y) * r_shoulder_t + rng.uniform(-6, 8)

    # Central ridge dividing lit (left/moonlit) face and shaded (right) face
    ridge_mid_x = peak_x + rng.uniform(-10, 8)
    ridge_mid_y = peak_y + height * 0.56
    ridge_bot_x = cx + rng.uniform(-14, 10)

    # Full mountain body (dark twilight rock)
    left_face = (
        f"M {peak_x:.1f} {peak_y:.1f} "
        f"L {l_sx:.1f} {l_sy:.1f} "
        f"L {left_base_x:.1f} {base_y:.1f} "
        f"L {ridge_bot_x:.1f} {base_y:.1f} "
        f"L {ridge_mid_x:.1f} {ridge_mid_y:.1f} Z"
    )
    right_face = (
        f"M {peak_x:.1f} {peak_y:.1f} "
        f"L {r_sx:.1f} {r_sy:.1f} "
        f"L {right_base_x:.1f} {base_y:.1f} "
        f"L {ridge_bot_x:.1f} {base_y:.1f} "
        f"L {ridge_mid_x:.1f} {ridge_mid_y:.1f} Z"
    )

    parts = [
        f'<path d="{left_face}" fill="url(#rockLight)"/>',
        f'<path d="{right_face}" fill="url(#rockDark)"/>',
    ]

    # Snow cap — taller/deeper on higher peaks, softer dustings on smaller hills
    if snow_ratio > 0.08:
        sr = min(0.56, snow_ratio)
        # Left snow edge follows upper left slope
        sl_x = peak_x + (l_sx - peak_x) * (sr / l_shoulder_t)
        sl_y = peak_y + (l_sy - peak_y) * (sr / l_shoulder_t)
        # Right snow edge follows upper right slope
        sr_x = peak_x + (r_sx - peak_x) * (sr / r_shoulder_t)
        sr_y = peak_y + (r_sy - peak_y) * (sr / r_shoulder_t)
        # Center snow tongue along the main ridge
        sc_x = peak_x + (ridge_mid_x - peak_x) * min(0.95, sr / 0.56)
        sc_y = peak_y + (ridge_mid_y - peak_y) * min(0.95, sr / 0.56)

        # Jagged glacial drips between left/center and center/right
        lj1_x = sl_x + (sc_x - sl_x) * 0.42
        lj1_y = sl_y + (sc_y - sl_y) * 0.42 + rng.uniform(5, 13) * (height / 140.0)
        lj2_x = sl_x + (sc_x - sl_x) * 0.72
        lj2_y = sl_y + (sc_y - sl_y) * 0.72 - rng.uniform(2, 7) * (height / 140.0)

        rj1_x = sc_x + (sr_x - sc_x) * 0.34
        rj1_y = sc_y + (sr_y - sc_y) * 0.34 + rng.uniform(4, 12) * (height / 140.0)
        rj2_x = sc_x + (sr_x - sc_x) * 0.68
        rj2_y = sc_y + (sr_y - sc_y) * 0.68 - rng.uniform(2, 7) * (height / 140.0)

        snow_left = (
            f"M {peak_x:.1f} {peak_y:.1f} "
            f"L {sl_x:.1f} {sl_y:.1f} "
            f"L {lj1_x:.1f} {lj1_y:.1f} "
            f"L {lj2_x:.1f} {lj2_y:.1f} "
            f"L {sc_x:.1f} {sc_y:.1f} Z"
        )
        snow_right = (
            f"M {peak_x:.1f} {peak_y:.1f} "
            f"L {sc_x:.1f} {sc_y:.1f} "
            f"L {rj1_x:.1f} {rj1_y:.1f} "
            f"L {rj2_x:.1f} {rj2_y:.1f} "
            f"L {sr_x:.1f} {sr_y:.1f} Z"
        )
        parts.append(f'<path d="{snow_left}" fill="url(#snowLight)"/>')
        parts.append(f'<path d="{snow_right}" fill="url(#snowShade)"/>')

    # Crisp moonlit ridge highlight along the lit upper slope
    parts.append(
        f'<path d="M {l_sx:.1f} {l_sy:.1f} L {peak_x:.1f} {peak_y:.1f}" '
        f'fill="none" stroke="#fff7ed" stroke-width="0.9" stroke-opacity="0.45"/>'
    )
    return "\n    ".join(parts)


def build_snowfall(seed: int = 42) -> str:
    """Create 3 depth layers of smoothly falling, gently swaying snowflakes."""
    rng = random.Random(seed)
    flakes = []

    # (count, min_r, max_r, min_dur, max_dur, min_op, max_op, sway)
    layers = [
        (34, 0.7, 1.2, 11.0, 17.0, 0.28, 0.50, 10),   # far slow flakes
        (26, 1.2, 1.9, 7.5, 11.5, 0.45, 0.72, 18),    # mid drifting flakes
        (14, 2.0, 2.8, 5.2, 7.8, 0.62, 0.88, 24),     # near foreground flakes
    ]

    for count, r_min, r_max, d_min, d_max, op_min, op_max, sway in layers:
        for _ in range(count):
            x = rng.uniform(10, WIDTH - 10)
            r = rng.uniform(r_min, r_max)
            dur = rng.uniform(d_min, d_max)
            delay = -rng.uniform(0, dur)
            op = rng.uniform(op_min, op_max)
            drift = rng.choice([-1, 1]) * rng.uniform(sway * 0.5, sway)
            col = rng.choice(["#ffffff", "#f1f5f9", "#e2d9f3"])

            flakes.append(
                f'<circle cx="{x:.1f}" cy="-10" r="{r:.2f}" fill="{col}" opacity="{op:.2f}">'
                f'<animate attributeName="cy" values="-12;{BASE_Y + 8}" dur="{dur:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="cx" values="{x:.1f};{x + drift:.1f};{x - drift * 0.4:.1f};{x + drift * 0.6:.1f}" dur="{dur:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'<animate attributeName="opacity" values="0;{op:.2f};{op:.2f};0" keyTimes="0;0.1;0.88;1" dur="{dur:.2f}s" begin="{delay:.2f}s" repeatCount="indefinite"/>'
                f'</circle>'
            )
    return "\n    ".join(flakes)


def generate_svg(cal_data: dict, username: str) -> str:
    cal = cal_data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]
    months = aggregate_months(days)

    if not months:
        months = [{"key": "2026-01", "label": "Jan", "year": 2026, "count": 0}]

    max_month = max(1, max(m["count"] for m in months))
    peak_month = max(months, key=lambda m: m["count"])

    # Current streak
    streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            streak += 1
        elif streak == 0:
            continue
        else:
            break

    # Subtle distant misty back-range silhouettes so the scene feels wide & deep
    back_range_pts = [
        (0, BASE_Y), (0, 212), (55, 178), (112, 198), (185, 152), (248, 186),
        (320, 148), (382, 176), (452, 138), (528, 180), (602, 146), (674, 172),
        (742, 136), (824, 170), (900, 148), (900, BASE_Y)
    ]
    back_d = "M " + " L ".join(f"{x} {y}" for x, y in back_range_pts) + " Z"

    # Build 12 monthly mountains sorted so taller/back peaks don't awkwardly slice shorter ones:
    # We'll draw alternating slightly back row then front row, keeping true left-to-right month spacing!
    n = len(months)
    margin = 42.0
    usable_w = WIDTH - 2 * margin
    step = usable_w / max(1, n - 1) if n > 1 else 0

    mtn_specs = []
    for i, m in enumerate(months):
        cx = margin + i * step
        c = m["count"]
        ratio = c / max_month if max_month > 0 else 0
        # Dramatic alpine scaling: quietest months = ~34px hills, busiest months = ~172px snow giants!
        height = 32.0 + (ratio ** 0.72) * 142.0
        half_w = 56.0 + (ratio ** 0.5) * 44.0
        lean = (-6.0 if i % 2 == 0 else 6.0) + (ratio - 0.5) * 4.0
        snow_ratio = 0.24 + ratio * 0.28 if c > 0 else 0.14
        mtn_specs.append({
            "index": i,
            "cx": cx,
            "count": c,
            "label": m["label"],
            "height": height,
            "half_w": half_w,
            "lean": lean,
            "snow_ratio": snow_ratio,
        })

    # Draw taller mountains slightly behind shorter adjacent ones so every peak stays readable
    draw_order = sorted(mtn_specs, key=lambda s: s["height"], reverse=True)
    mountains_svg = []
    for s in draw_order:
        mountains_svg.append(
            build_mountain(
                cx=s["cx"],
                base_y=BASE_Y,
                half_w=s["half_w"],
                height=s["height"],
                lean=s["lean"],
                snow_ratio=s["snow_ratio"],
                seed=100 + s["index"] * 17,
            )
        )

    # Subtle glowing summit marker on the single highest month peak
    top_spec = max(mtn_specs, key=lambda s: s["count"])
    tx = top_spec["cx"] + top_spec["lean"]
    ty = BASE_Y - top_spec["height"]
    anchor = "end" if tx > WIDTH - 120 else ("start" if tx < 120 else "middle")
    lx = tx - 8 if anchor == "end" else (tx + 8 if anchor == "start" else tx)
    summit_badge = (
        f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="8" fill="#fde68a" opacity="0.22">'
        f'<animate attributeName="r" values="5;11;5" dur="3.4s" repeatCount="indefinite"/>'
        f'<animate attributeName="opacity" values="0.34;0.08;0.34" dur="3.4s" repeatCount="indefinite"/>'
        f'</circle>'
        f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="2.6" fill="#fff7ed"/>'
        f'<text x="{lx:.1f}" y="{max(64, ty - 12):.1f}" text-anchor="{anchor}" '
        f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
        f'font-size="11" font-weight="600" fill="#fde68a">{top_spec["label"]}: {top_spec["count"]}</text>'
    )

    # Clean month labels centered directly beneath each mountain
    labels_svg = []
    for s in mtn_specs:
        is_peak = s["index"] == top_spec["index"]
        col = "#fde68a" if is_peak else "#b4a7c7"
        fw = "700" if is_peak else "500"
        labels_svg.append(
            f'<text x="{s["cx"]:.1f}" y="286" text-anchor="middle" '
            f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
            f'font-size="10.5" font-weight="{fw}" fill="{col}">{s["label"]}</text>'
        )

    # Twinkling stars in upper twilight sky
    star_seeds = [
        (48, 38, 1.2, "#fde68a", 0.85, "4.2s"),
        (124, 62, 0.9, "#fff7ed", 0.65, "3.4s"),
        (206, 28, 1.3, "#a78bfa", 0.78, "5.1s"),
        (288, 72, 0.9, "#fff7ed", 0.55, "3.1s"),
        (366, 36, 1.1, "#fde68a", 0.72, "4.6s"),
        (442, 24, 1.0, "#e2d9f3", 0.68, "3.9s"),
        (526, 54, 0.9, "#fff7ed", 0.58, "4.8s"),
        (612, 30, 1.3, "#fde68a", 0.82, "3.6s"),
        (694, 58, 1.0, "#a78bfa", 0.64, "4.4s"),
        (762, 34, 1.1, "#fff7ed", 0.74, "5.0s"),
        (854, 72, 0.9, "#e2d9f3", 0.60, "3.7s"),
    ]
    stars_svg = "".join(
        f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{scol}" opacity="{sop}">'
        f'<animate attributeName="opacity" values="{sop};{max(0.15, sop - 0.45):.2f};{sop}" dur="{dur}" repeatCount="indefinite"/>'
        f'</circle>'
        for sx, sy, sr, scol, sop, dur in star_seeds
    )

    snowfall_svg = build_snowfall(seed=2026)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="100%" role="img" aria-label="{username}'s Snowy Contribution Mountain Range">
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#090c1a"/>
      <stop offset="48%" stop-color="#17142e"/>
      <stop offset="100%" stop-color="#2e1f47"/>
    </linearGradient>
    <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fde68a" stop-opacity="0.34"/>
      <stop offset="48%" stop-color="#a78bfa" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#0b0d1b" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="rockLight" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#433261"/>
      <stop offset="100%" stop-color="#1e1733"/>
    </linearGradient>
    <linearGradient id="rockDark" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#231936"/>
      <stop offset="100%" stop-color="#0f0c1f"/>
    </linearGradient>
    <linearGradient id="snowLight" x1="0" y1="0" x2="0.4" y2="1">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="65%" stop-color="#e9e5f5"/>
      <stop offset="100%" stop-color="#cbd5e1"/>
    </linearGradient>
    <linearGradient id="snowShade" x1="0" y1="0" x2="0.6" y2="1">
      <stop offset="0%" stop-color="#cbd5e1"/>
      <stop offset="100%" stop-color="#7c7399"/>
    </linearGradient>
    <linearGradient id="mistGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#e2d9f3" stop-opacity="0"/>
      <stop offset="70%" stop-color="#c4b5fd" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#0b0d1b" stop-opacity="0.65"/>
    </linearGradient>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" ry="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Twilight Sky -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="url(#skyGrad)"/>

    <!-- Stars & Moon -->
    {stars_svg}
    <circle cx="808" cy="54" r="62" fill="url(#moonGlow)"/>
    <path d="M 812 37 A 17 17 0 1 0 825 65 A 13.5 13.5 0 1 1 812 37 Z" fill="#fef3c7"/>

    <!-- Distant Misty Alpine Backdrop -->
    <path d="{back_d}" fill="#1b1533" opacity="0.72"/>

    <!-- 12 Sculpted Snow-Covered Monthly Mountains -->
    {"".join(mountains_svg)}

    <!-- Drifting Valley Mist -->
    <rect x="0" y="210" width="{WIDTH}" height="56" fill="url(#mistGrad)"/>

    <!-- Summit Marker on Highest Month -->
    {summit_badge}

    <!-- Dynamic Falling Snowfall -->
    {snowfall_svg}

    <!-- Ground Snowbank & Month Labels -->
    <rect x="0" y="{BASE_Y}" width="{WIDTH}" height="{HEIGHT - BASE_Y}" fill="#0b0d1b"/>
    <path d="M 0 {BASE_Y} Q 150 {BASE_Y - 5} 300 {BASE_Y} T 600 {BASE_Y} T 900 {BASE_Y} L 900 {BASE_Y + 4} L 0 {BASE_Y + 4} Z" fill="#cbd5e1" opacity="0.22"/>
    <line x1="0" y1="{BASE_Y}" x2="{WIDTH}" y2="{BASE_Y}" stroke="#312046" stroke-width="1"/>
    {"".join(labels_svg)}

    <!-- Clean Minimal Header -->
    <text x="26" y="34" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="16" font-weight="700" fill="#fde68a">Alpine Contributions</text>
    <text x="26" y="52" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="11.5" fill="#e2d9f3" opacity="0.85">{total} contributions · {streak}-day streak</text>

    <text x="{WIDTH - 26}" y="34" text-anchor="end" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="10.5" fill="#b4a7c7">Highest Peak</text>
    <text x="{WIDTH - 26}" y="52" text-anchor="end" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="12.5" font-weight="700" fill="#fff7ed">{peak_month["label"]} · {peak_month["count"]}</text>
  </g>

  <!-- Card Border -->
  <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" ry="12" fill="none" stroke="#312046" stroke-width="1.2"/>
</svg>
"""
    return svg


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--username", default=os.environ.get("GITHUB_USERNAME", "strikerAmish"))
    parser.add_argument("--input", help="Optional local GraphQL JSON file instead of API fetch")
    parser.add_argument("--output", default="contribution-mountains.svg")
    args = parser.parse_args()

    if args.input:
        with open(args.input, "r", encoding="utf-8") as f:
            cal_data = json.load(f)
    else:
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("GITHUB_TOKEN is required when --input is not provided.")
        cal_data = fetch_calendar(args.username, token)

    svg = generate_svg(cal_data, args.username)
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(svg)
    print(f"Wrote {args.output} ({len(svg)} bytes)")


if __name__ == "__main__":
    main()
