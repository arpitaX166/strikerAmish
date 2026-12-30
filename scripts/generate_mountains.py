#!/usr/bin/env python3
"""Generate a twilight mountain-range SVG from a GitHub contribution calendar."""

import argparse
import json
import math
import os
import urllib.request
from datetime import datetime


WIDTH = 900
HEIGHT = 300
PAD_X = 0
BASE_Y = 258
TOP_SAFE_Y = 72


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


def fmt_date(iso_date: str) -> str:
    try:
        dt = datetime.strptime(iso_date, "%Y-%m-%d")
        return dt.strftime("%b %d").replace(" 0", " ")
    except ValueError:
        return iso_date


def scale_height(val: float, max_val: float, max_height: float, gamma: float = 0.58) -> float:
    if max_val <= 0 or val <= 0:
        return 0.0
    norm = min(1.0, val / max_val)
    return (norm ** gamma) * max_height


def ridge_path(points: list[tuple[float, float]], base_y: float = BASE_Y) -> tuple[str, str]:
    """Return (filled_polygon_path, stroke_ridge_path) with crisp alpine segments."""
    if not points:
        return "", ""
    stroke_cmds = [f"M {points[0][0]:.1f} {points[0][1]:.1f}"]
    for x, y in points[1:]:
        stroke_cmds.append(f"L {x:.1f} {y:.1f}")
    stroke_d = " ".join(stroke_cmds)
    fill_d = f"M {points[0][0]:.1f} {base_y:.1f} L {points[0][0]:.1f} {points[0][1]:.1f} " + " ".join(
        f"L {x:.1f} {y:.1f}" for x, y in points[1:]
    ) + f" L {points[-1][0]:.1f} {base_y:.1f} Z"
    return fill_d, stroke_d


def generate_svg(cal_data: dict, username: str) -> str:
    cal = cal_data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    total = cal["totalContributions"]
    weeks = cal["weeks"]
    days = [d for w in weeks for d in w["contributionDays"]]

    if not days:
        days = [{"date": "2026-01-01", "contributionCount": 0}]

    # Peak day across the year
    peak_day = max(days, key=lambda d: d["contributionCount"])
    max_daily = max(1, peak_day["contributionCount"])

    # Weekly totals & weekly max
    weekly_totals = [sum(d["contributionCount"] for d in w["contributionDays"]) for w in weeks]
    max_weekly = max(1, max(weekly_totals) if weekly_totals else 1)

    # Current streak (trailing consecutive days > 0)
    streak = 0
    for d in reversed(days):
        if d["contributionCount"] > 0:
            streak += 1
        elif streak == 0:
            # Allow today to be 0 if user hasn't committed yet
            continue
        else:
            break

    # Build 3 alpine silhouettes spanning full width (0 .. WIDTH)
    n_weeks = len(weeks)

    # 1. Far range: smoothed rolling 3-week peak (creates majestic backdrop mountains)
    far_pts: list[tuple[float, float]] = []
    for i in range(n_weeks):
        x = (i / max(1, n_weeks - 1)) * WIDTH
        window = weekly_totals[max(0, i - 1) : min(n_weeks, i + 2)]
        val = max(window) if window else 0
        # Slight ambient alpine baseline so quiet stretches still feel like distant foothills
        ambient = 16.0 + 14.0 * math.sin(i * 0.55 + 0.4) ** 2 + 9.0 * math.cos(i * 1.3) ** 2
        h = ambient + scale_height(val, max_weekly, 150.0, gamma=0.52)
        far_pts.append((x, BASE_Y - h))

    # 2. Mid range: weekly totals (crisp rose-rimmed peaks)
    mid_pts: list[tuple[float, float]] = []
    for i, wtot in enumerate(weekly_totals):
        x = (i / max(1, n_weeks - 1)) * WIDTH
        ambient = 10.0 + 9.0 * math.sin(i * 0.9 + 1.2) ** 2 + 5.0 * math.cos(i * 1.8) ** 2
        h = ambient + scale_height(wtot, max_weekly, 128.0, gamma=0.55)
        mid_pts.append((x, BASE_Y - h))

    # 3. Front range: recent 56 days daily peaks (glowing amber ridge!)
    recent_days = days[-56:] if len(days) >= 56 else days
    n_recent = len(recent_days)
    front_pts: list[tuple[float, float]] = []
    for i, d in enumerate(recent_days):
        x = (i / max(1, n_recent - 1)) * WIDTH
        c = d["contributionCount"]
        ambient = 6.0 + 4.5 * math.sin(i * 0.42 + 0.7) ** 2
        h = ambient + scale_height(c, max_daily, 112.0, gamma=0.60)
        front_pts.append((x, BASE_Y - h))

    far_fill, far_stroke = ridge_path(far_pts)
    mid_fill, mid_stroke = ridge_path(mid_pts)
    front_fill, front_stroke = ridge_path(front_pts)

    # Beacon markers on the top 3 active days in the recent 56-day front range
    indexed_recent = [(i, d) for i, d in enumerate(recent_days) if d["contributionCount"] > 0]
    top_beacons = sorted(indexed_recent, key=lambda pair: pair[1]["contributionCount"], reverse=True)[:3]
    beacon_svg_parts = []
    for idx, d in top_beacons:
        bx, by = front_pts[idx]
        c = d["contributionCount"]
        beacon_svg_parts.append(
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="9" fill="#f59e0b" opacity="0.20">'
            f'<animate attributeName="r" values="6;12;6" dur="3.2s" repeatCount="indefinite"/>'
            f'<animate attributeName="opacity" values="0.32;0.08;0.32" dur="3.2s" repeatCount="indefinite"/>'
            f'</circle>'
            f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="3.2" fill="#fde68a" stroke="#f59e0b" stroke-width="1.2"/>'
        )
        # Label only the single highest recent peak so the SVG stays uncluttered
        if d["date"] == top_beacons[0][1]["date"]:
            anchor = "end" if bx > WIDTH - 110 else ("start" if bx < 110 else "middle")
            lx = bx - 8 if anchor == "end" else (bx + 8 if anchor == "start" else bx)
            ly = max(TOP_SAFE_Y + 8, by - 14)
            beacon_svg_parts.append(
                f'<text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anchor}" '
                f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
                f'font-size="11" font-weight="600" fill="#fde68a">{c} · {fmt_date(d["date"])}</text>'
            )

    # Month labels across the full 52-week span (far/mid axis)
    seen_months: set[str] = set()
    month_labels = []
    for i, w in enumerate(weeks):
        if not w["contributionDays"]:
            continue
        dt_str = w["contributionDays"][0]["date"]
        try:
            dt = datetime.strptime(dt_str, "%Y-%m-%d")
        except ValueError:
            continue
        mkey = dt.strftime("%Y-%m")
        if mkey not in seen_months:
            seen_months.add(mkey)
            mx = (i / max(1, n_weeks - 1)) * (WIDTH - 48) + 24
            # Avoid crowding near very edge
            month_labels.append(
                f'<text x="{mx:.1f}" y="281" text-anchor="middle" '
                f'font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" '
                f'font-size="10.5" fill="#94a3b8" opacity="0.85">{dt.strftime("%b")}</text>'
            )

    # Deterministic twinkling stars in the twilight sky
    stars_svg = []
    star_seeds = [
        (54, 42, 1.3, "#fde68a", 0.9, "4.1s"),
        (118, 68, 1.0, "#fff7ed", 0.65, "3.3s"),
        (182, 31, 1.4, "#a78bfa", 0.8, "5.2s"),
        (246, 82, 0.9, "#fff7ed", 0.55, "2.9s"),
        (312, 48, 1.2, "#fde68a", 0.75, "4.6s"),
        (388, 28, 1.1, "#e2d9f3", 0.7, "3.8s"),
        (442, 64, 0.9, "#fff7ed", 0.55, "4.9s"),
        (518, 36, 1.5, "#fde68a", 0.85, "3.5s"),
        (574, 74, 1.0, "#a78bfa", 0.65, "4.2s"),
        (638, 26, 1.2, "#fff7ed", 0.75, "5.0s"),
        (694, 58, 0.9, "#e2d9f3", 0.6, "3.1s"),
        (752, 86, 1.1, "#fde68a", 0.7, "4.4s"),
        (842, 38, 1.2, "#fff7ed", 0.8, "3.9s"),
        (868, 92, 0.9, "#a78bfa", 0.55, "4.7s"),
        (29, 98, 1.0, "#fff7ed", 0.55, "3.6s"),
        (158, 102, 0.8, "#fde68a", 0.5, "5.1s"),
        (476, 94, 1.0, "#e2d9f3", 0.5, "3.4s"),
        (612, 98, 0.8, "#fde68a", 0.45, "4.5s"),
    ]
    for sx, sy, sr, scol, sop, dur in star_seeds:
        stars_svg.append(
            f'<circle cx="{sx}" cy="{sy}" r="{sr}" fill="{scol}" opacity="{sop}">'
            f'<animate attributeName="opacity" values="{sop};{max(0.15, sop - 0.45):.2f};{sop}" dur="{dur}" repeatCount="indefinite"/>'
            f'</circle>'
        )

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="100%" role="img" aria-label="{username}'s GitHub Contribution Mountain Range">
  <defs>
    <linearGradient id="skyGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#0b0d1b"/>
      <stop offset="55%" stop-color="#1b1530"/>
      <stop offset="100%" stop-color="#312046"/>
    </linearGradient>
    <radialGradient id="moonGlow" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#fde68a" stop-opacity="0.38"/>
      <stop offset="45%" stop-color="#f59e0b" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="farGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#2e214a" stop-opacity="0.92"/>
      <stop offset="100%" stop-color="#191630" stop-opacity="0.98"/>
    </linearGradient>
    <linearGradient id="midGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#3b1d45" stop-opacity="0.94"/>
      <stop offset="100%" stop-color="#1c1226" stop-opacity="0.98"/>
    </linearGradient>
    <linearGradient id="frontGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#1a122b"/>
      <stop offset="100%" stop-color="#0b0d1b"/>
    </linearGradient>
    <linearGradient id="mistGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="#fb7185" stop-opacity="0"/>
      <stop offset="100%" stop-color="#f59e0b" stop-opacity="0.14"/>
    </linearGradient>
    <filter id="ridgeGlow" x="-5%" y="-20%" width="110%" height="140%">
      <feGaussianBlur stdDeviation="2.2" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="{WIDTH - 1}" height="{HEIGHT - 1}" rx="12" ry="12"/>
    </clipPath>
  </defs>

  <g clip-path="url(#cardClip)">
    <!-- Twilight Sky -->
    <rect x="0" y="0" width="{WIDTH}" height="{HEIGHT}" fill="url(#skyGrad)"/>

    <!-- Subtle Moon Glow + Crescent -->
    <circle cx="804" cy="54" r="56" fill="url(#moonGlow)"/>
    <path d="M 808 38 A 16 16 0 1 0 820 64 A 13 13 0 1 1 808 38 Z" fill="#fde68a"/>

    <!-- Stars -->
    {"".join(stars_svg)}

    <!-- Far Alpine Range (52-week rolling peak) -->
    <path d="{far_fill}" fill="url(#farGrad)"/>
    <path d="{far_stroke}" fill="none" stroke="#a78bfa" stroke-width="1.2" stroke-opacity="0.45"/>

    <!-- Mid Range (weekly totals, rose rim) -->
    <path d="{mid_fill}" fill="url(#midGrad)"/>
    <path d="{mid_stroke}" fill="none" stroke="#fb7185" stroke-width="1.5" stroke-opacity="0.65"/>

    <!-- Soft Twilight Mist -->
    <rect x="0" y="190" width="{WIDTH}" height="68" fill="url(#mistGrad)"/>

    <!-- Front Range (recent 56 days, glowing amber ridge) -->
    <path d="{front_fill}" fill="url(#frontGrad)"/>
    <path d="{front_stroke}" fill="none" stroke="#f59e0b" stroke-width="2.1" stroke-linejoin="round" filter="url(#ridgeGlow)"/>

    <!-- Summit Beacons -->
    {"".join(beacon_svg_parts)}

    <!-- Base Ground & Month Timeline -->
    <rect x="0" y="{BASE_Y}" width="{WIDTH}" height="{HEIGHT - BASE_Y}" fill="#0b0d1b"/>
    <line x1="0" y1="{BASE_Y}" x2="{WIDTH}" y2="{BASE_Y}" stroke="#312046" stroke-width="1"/>
    {"".join(month_labels)}

    <!-- Top-Left Title -->
    <text x="26" y="34" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="16" font-weight="700" fill="#f59e0b">Contribution Range</text>
    <text x="26" y="53" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="11.5" fill="#e2d9f3" opacity="0.85">{total} contributions in the last year  ·  {streak}-day streak</text>

    <!-- Subtle Legend -->
    <g transform="translate(26, 70)">
      <line x1="0" y1="0" x2="12" y2="0" stroke="#a78bfa" stroke-width="2"/>
      <text x="17" y="3.5" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="9.5" fill="#b4a7c7">Yearly Peaks</text>
      <line x1="90" y1="0" x2="102" y2="0" stroke="#fb7185" stroke-width="2"/>
      <text x="107" y="3.5" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="9.5" fill="#b4a7c7">Weekly</text>
      <line x1="154" y1="0" x2="166" y2="0" stroke="#f59e0b" stroke-width="2"/>
      <text x="171" y="3.5" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="9.5" fill="#b4a7c7">Last 56 Days</text>
    </g>

    <!-- Top-Right Peak Callout -->
    <text x="{WIDTH - 26}" y="34" text-anchor="end" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="11" fill="#b4a7c7">Highest Summit</text>
    <text x="{WIDTH - 26}" y="53" text-anchor="end" font-family="ui-sans-serif, system-ui, -apple-system, sans-serif" font-size="13" font-weight="700" fill="#fff7ed">{peak_day["contributionCount"]} · {fmt_date(peak_day["date"])}</text>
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
