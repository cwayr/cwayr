#!/usr/bin/env python3
"""
Generate dark/light SVG assets for cwayr's GitHub profile README:
  1. Lo-fi pixel hero banner (assets/banner-dark.svg, assets/banner-light.svg)
  2. Lo-fi pixel activity pulse & language split card (assets/stats-dark.svg, assets/stats-light.svg)
     - 12-month segmented pixel equalizer (monthly contribution rhythm)
     - 7-day weekly cadence bars (Mon–Sun)
     - Byte-weighted Top Languages across private + public repos (via PROFILE_TOKEN)

Zero external dependencies — uses only the Python standard library.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"

# ---------------------------------------------------------------------------
# Color Palettes (muted ayu-mirage inspired dark + warm editorial paper light)
# ---------------------------------------------------------------------------
THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "bg": "#1a1f29",
        "bg_card": "#1a1f29",
        "bg_elevated": "#232a38",
        "border": "#2e3748",
        "border_soft": "#262e3d",
        "text": "#d9dfe7",
        "text_muted": "#8a95a5",
        "text_dim": "#5c6773",
        "accent": "#e6b450",      # warm amber lamp glow
        "sage": "#87c38f",        # soft pixel plant green
        "sage_dark": "#568a62",
        "coral": "#e07a5f",       # terracotta / warm highlight
        "sky_top": "#121722",
        "sky_bot": "#1d2638",
        "window_frame": "#333d4f",
        "desk": "#2c2826",
        "desk_edge": "#3d3632",
        "mug": "#d9dfe7",
        "coffee": "#6f4e37",
        "steam": "#8a95a5",
        "monitor_bezel": "#353e4f",
        "monitor_screen": "#141923",
        "star": "#f0dca8",
        "moon": "#f2d28b",
        "lamp_glow": "#e6b450",
        "bar_track": "#232a38",
        "bar_low": "#5c533b",
        "bar_mid": "#a8833e",
        "bar_high": "#e6b450",
        "bar_peak": "#f5cc78",
        "rhythm_fill": "#87c38f",
        "rhythm_peak": "#e6b450",
    },
    "light": {
        "bg": "#faf7f2",
        "bg_card": "#faf7f2",
        "bg_elevated": "#efe9de",
        "border": "#ddd5c7",
        "border_soft": "#e6dfd3",
        "text": "#2c2a29",
        "text_muted": "#6e685f",
        "text_dim": "#9c9488",
        "accent": "#c87d32",      # warm ochre / amber
        "sage": "#5a8f69",
        "sage_dark": "#3f6b4c",
        "coral": "#c45b44",
        "sky_top": "#d8e6ef",
        "sky_bot": "#eef4f7",
        "window_frame": "#bfb5a6",
        "desk": "#cbbba5",
        "desk_edge": "#b5a38c",
        "mug": "#d9cfc1",
        "coffee": "#6f4e37",
        "steam": "#9c9488",
        "monitor_bezel": "#4a4642",
        "monitor_screen": "#252932",
        "star": "#ffffff",
        "moon": "#e6b450",
        "lamp_glow": "#e6b450",
        "bar_track": "#ece5d9",
        "bar_low": "#dcc7a2",
        "bar_mid": "#d49f55",
        "bar_high": "#c87d32",
        "bar_peak": "#a35b1c",
        "rhythm_fill": "#5a8f69",
        "rhythm_peak": "#c87d32",
    },
}

LANG_COLORS: dict[str, str] = {
    "TypeScript": "#6cb6ff",
    "Go": "#76d7c4",
    "Python": "#e6b450",
    "JavaScript": "#f2cc7e",
    "Rust": "#e07a5f",
    "Svelte": "#e07a5f",
    "PLpgSQL": "#e07a5f",
    "GDScript": "#b89cf0",
    "Lua": "#b89cf0",
    "Shell": "#87c38f",
    "HTML": "#d98880",
    "CSS": "#85c1e9",
}

MONTH_NAMES = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
WEEKDAY_NAMES = ["MON", "TUE", "WED", "THU", "FRI", "SAT", "SUN"]


def corner_pixels(width: int, height: int, color: str) -> str:
    pts = [(12, 12), (width - 16, 12), (12, height - 16), (width - 16, height - 16)]
    return "\n    ".join(
        f'<rect x="{x}" y="{y}" width="4" height="4" fill="{color}" fill-opacity="0.7"/>'
        for x, y in pts
    )


# ---------------------------------------------------------------------------
# 1. Lo-Fi Pixel Hero Banner SVG (820 x 200)
# ---------------------------------------------------------------------------
def build_banner_svg(mode: str) -> str:
    t = THEMES[mode]
    is_dark = mode == "dark"

    def px(x: int, y: int, w: int, h: int, fill: str, opacity: float = 1.0, cls: str = "") -> str:
        op = f' fill-opacity="{opacity}"' if opacity < 1.0 else ""
        cl = f' class="{cls}"' if cls else ""
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{op}{cl}/>'

    scene_parts: list[str] = []

    # Window frame (x=520..668, y=28..120)
    scene_parts.append(px(520, 28, 148, 92, t["window_frame"]))
    scene_parts.append(px(524, 32, 140, 84, t["sky_top"]))
    scene_parts.append(px(524, 72, 140, 44, t["sky_bot"]))

    if is_dark:
        for mx, my in [(544, 44), (548, 44), (540, 48), (544, 48), (540, 52), (544, 52), (544, 56), (548, 56)]:
            scene_parts.append(px(mx, my, 4, 4, t["moon"]))
        stars = [(572, 42, "tw1"), (604, 50, "tw2"), (636, 40, "tw1"), (648, 58, "tw2"), (588, 62, "tw1"), (620, 44, "tw2")]
        for sx, sy, cls in stars:
            scene_parts.append(px(sx, sy, 4, 4, t["star"], 0.85, cls))
        skyline = [
            (524, 96, 16, 20), (540, 88, 20, 28), (560, 100, 16, 16),
            (576, 84, 24, 32), (600, 94, 16, 22), (616, 90, 20, 26), (636, 98, 28, 18),
        ]
        for bx, by, bw, bh in skyline:
            scene_parts.append(px(bx, by, bw, bh, "#141924"))
        for wx, wy in [(546, 94), (552, 102), (582, 92), (590, 92), (586, 102), (622, 96), (644, 104)]:
            scene_parts.append(px(wx, wy, 4, 4, t["accent"], 0.75))
    else:
        scene_parts.append(px(540, 42, 16, 16, t["moon"], 0.9))
        scene_parts.append(px(544, 38, 8, 24, t["moon"], 0.9))
        scene_parts.append(px(536, 46, 24, 8, t["moon"], 0.9))
        scene_parts.append(px(584, 46, 28, 8, "#ffffff", 0.9))
        scene_parts.append(px(590, 42, 16, 4, "#ffffff", 0.9))
        scene_parts.append(px(624, 58, 24, 8, "#ffffff", 0.85))
        scene_parts.append(px(630, 54, 12, 4, "#ffffff", 0.85))
        scene_parts.append(px(524, 96, 48, 20, "#a9c2b5"))
        scene_parts.append(px(536, 92, 24, 4, "#a9c2b5"))
        scene_parts.append(px(572, 92, 52, 24, "#96b3a4"))
        scene_parts.append(px(588, 88, 24, 4, "#96b3a4"))
        scene_parts.append(px(620, 98, 44, 18, "#83a393"))

    # Window muntins & sill
    scene_parts.append(px(592, 32, 4, 84, t["window_frame"]))
    scene_parts.append(px(524, 72, 140, 4, t["window_frame"]))
    scene_parts.append(px(516, 120, 156, 6, t["window_frame"]))

    # Potted plant on windowsill
    scene_parts.append(px(532, 108, 16, 12, t["coral"]))
    scene_parts.append(px(530, 106, 20, 4, t["coral"]))
    scene_parts.append(px(538, 98, 4, 8, t["sage_dark"]))
    scene_parts.append(px(534, 94, 4, 8, t["sage"]))
    scene_parts.append(px(542, 92, 4, 10, t["sage"]))
    scene_parts.append(px(538, 90, 4, 4, t["sage"]))
    scene_parts.append(px(530, 98, 4, 4, t["sage"]))
    scene_parts.append(px(546, 96, 4, 4, t["sage"]))

    # Desk surface
    scene_parts.append(px(496, 156, 300, 6, t["desk_edge"]))
    scene_parts.append(px(496, 162, 300, 18, t["desk"]))

    # Retro monitor
    scene_parts.append(px(710, 146, 16, 10, t["monitor_bezel"]))
    scene_parts.append(px(698, 152, 40, 4, t["monitor_bezel"]))
    scene_parts.append(px(676, 94, 84, 54, t["monitor_bezel"]))
    scene_parts.append(px(682, 100, 72, 42, t["monitor_screen"]))
    scene_parts.append(px(688, 106, 16, 3, t["accent"]))
    scene_parts.append(px(708, 106, 24, 3, t["text_muted"]))
    scene_parts.append(px(694, 113, 28, 3, t["sage"]))
    scene_parts.append(px(694, 120, 20, 3, t["text_muted"]))
    scene_parts.append(px(718, 120, 14, 3, t["coral"]))
    scene_parts.append(px(688, 127, 10, 3, t["text_dim"]))
    scene_parts.append(px(702, 127, 5, 3, t["accent"], 1.0, "blink"))
    scene_parts.append(px(750, 144, 4, 2, t["sage"]))

    # Split ergonomic keyboard
    scene_parts.append(px(674, 158, 28, 4, t["monitor_bezel"]))
    scene_parts.append(px(714, 158, 28, 4, t["monitor_bezel"]))

    # Steaming pixel coffee mug
    scene_parts.append(px(610, 136, 22, 20, t["mug"]))
    scene_parts.append(px(612, 136, 18, 4, t["coffee"]))
    scene_parts.append(px(632, 140, 6, 4, t["mug"]))
    scene_parts.append(px(636, 144, 4, 6, t["mug"]))
    scene_parts.append(px(632, 150, 6, 4, t["mug"]))
    scene_parts.append(px(616, 128, 3, 4, t["steam"], 0.65, "st1"))
    scene_parts.append(px(623, 124, 3, 4, t["steam"], 0.55, "st2"))
    scene_parts.append(px(619, 118, 3, 4, t["steam"], 0.45, "st1"))

    # Desk lamp
    scene_parts.append(px(772, 152, 18, 4, t["monitor_bezel"]))
    scene_parts.append(px(780, 122, 4, 30, t["monitor_bezel"]))
    scene_parts.append(px(766, 112, 22, 10, t["accent"]))
    if is_dark:
        scene_parts.append(f'<polygon points="766,122 788,122 796,156 756,156" fill="{t["lamp_glow"]}" fill-opacity="0.09"/>')

    scene_svg = "\n    ".join(scene_parts)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="200" viewBox="0 0 820 200" role="img" aria-label="Caleb Waymeyer — cwayr">
  <style>
    .title {{ font: 600 28px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text"]}; letter-spacing: -0.5px; }}
    .handle {{ font: 500 13px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["accent"]}; letter-spacing: 0.8px; }}
    .sub {{ font: 400 13.5px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: {t["text_muted"]}; }}
    .meta {{ font: 500 11px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; letter-spacing: 0.6px; }}
    .blink {{ animation: blink 1.2s steps(1, end) infinite; }}
    .tw1 {{ animation: tw 3.6s ease-in-out infinite; }}
    .tw2 {{ animation: tw 4.4s ease-in-out 1.4s infinite; }}
    .st1 {{ animation: steam 3.2s ease-in-out infinite; }}
    .st2 {{ animation: steam 3.2s ease-in-out 1.6s infinite; }}
    @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
    @keyframes tw {{ 0%, 100% {{ opacity: 0.9; }} 50% {{ opacity: 0.25; }} }}
    @keyframes steam {{ 0%, 100% {{ transform: translateY(0px); opacity: 0.55; }} 50% {{ transform: translateY(-4px); opacity: 0.15; }} }}
  </style>

  <rect x="0.5" y="0.5" width="819" height="199" rx="10" fill="{t["bg"]}" stroke="{t["border"]}"/>

  <g shape-rendering="crispEdges">
    {corner_pixels(820, 200, t["accent"])}
  </g>

  <text x="42" y="54" class="handle">@cwayr</text>
  <text x="42" y="92" class="title">Caleb Waymeyer</text>
  <text x="42" y="120" class="sub">Full-stack engineer into AI, automation, and data scraping.</text>

  <g shape-rendering="crispEdges">
    <rect x="42" y="138" width="24" height="2" fill="{t["accent"]}"/>
    <rect x="70" y="138" width="8" height="2" fill="{t["sage"]}"/>
    <rect x="82" y="138" width="4" height="2" fill="{t["coral"]}"/>
  </g>

  <text x="42" y="164" class="meta">FULL STACK  ·  AI  ·  AUTOMATION  ·  SCRAPING</text>

  <g shape-rendering="crispEdges">
    {scene_svg}
  </g>
</svg>
'''


# ---------------------------------------------------------------------------
# 2. Lo-Fi Pixel Monthly Pulse, Weekly Rhythm & Language Split Card
# ---------------------------------------------------------------------------
def graphql_query(query: str, token: str | None) -> dict[str, Any] | None:
    if token:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "cwayr-profile-gen",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        }
        body = json.dumps({"query": query}).encode("utf-8")
        try:
            req = urllib.request.Request("https://api.github.com/graphql", data=body, headers=headers, method="POST")
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError):
            return None

    if shutil.which("gh"):
        try:
            proc = subprocess.run(
                ["gh", "api", "graphql", "-f", f"query={query}"],
                capture_output=True,
                text=True,
                timeout=15,
                check=True,
            )
            return json.loads(proc.stdout)
        except (subprocess.SubprocessError, json.JSONDecodeError):
            return None
    return None


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, int]:
    active_days = sum(1 for d in days if d.get("contributionCount", 0) > 0)
    best = 0
    run = 0
    for d in days:
        if d.get("contributionCount", 0) > 0:
            run += 1
            best = max(best, run)
        else:
            run = 0

    cur = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx].get("contributionCount", 0) == 0:
        idx -= 1
    while idx >= 0 and days[idx].get("contributionCount", 0) > 0:
        cur += 1
        idx -= 1

    return active_days, cur, best


def aggregate_monthly_and_weekly(days: list[dict[str, Any]]) -> tuple[list[tuple[str, int]], list[tuple[str, int]]]:
    """Return last 12 months [(label, count), ...] and Mon-Sun [(label, count), ...]."""
    monthly_map: dict[tuple[int, int], int] = {}
    weekday_totals = [0] * 7  # 0=Mon .. 6=Sun

    for d in days:
        cnt = int(d.get("contributionCount", 0))
        parsed = dt.date.fromisoformat(d["date"])
        ym = (parsed.year, parsed.month)
        monthly_map[ym] = monthly_map.get(ym, 0) + cnt
        weekday_totals[parsed.weekday()] += cnt

    sorted_months = sorted(monthly_map.items())[-12:]
    months = [(MONTH_NAMES[m - 1], cnt) for (_, m), cnt in sorted_months]
    weekdays = [(WEEKDAY_NAMES[i], weekday_totals[i]) for i in range(7)]
    return months, weekdays


def fetch_activity_data(username: str) -> dict[str, Any]:
    profile_token = os.environ.get("PROFILE_TOKEN")
    token = profile_token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")

    cal_query = f'''
    {{
      user(login: "{username}") {{
        contributionsCollection {{
          contributionCalendar {{
            totalContributions
            weeks {{
              contributionDays {{
                contributionCount
                date
                weekday
              }}
            }}
          }}
        }}
      }}
    }}
    '''

    data: dict[str, Any] = {
        "total_contributions": 0,
        "active_days": 0,
        "current_streak": 0,
        "best_streak": 0,
        "months": [(m, 0) for m in MONTH_NAMES],
        "weekdays": [(w, 0) for w in WEEKDAY_NAMES],
        "languages": [],
    }

    res = graphql_query(cal_query, token)
    if res and res.get("data", {}).get("user"):
        cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = cal.get("weeks", [])
        flat_days = [d for w in weeks for d in w.get("contributionDays", [])]
        data["total_contributions"] = cal.get("totalContributions", 0)
        active, cur, best = compute_streaks(flat_days)
        data["active_days"] = active
        data["current_streak"] = cur
        data["best_streak"] = best
        if flat_days:
            data["months"], data["weekdays"] = aggregate_monthly_and_weekly(flat_days)

    if profile_token:
        lang_query = '''
        {
          viewer {
            repositories(ownerAffiliations: OWNER, isFork: false, first: 100, orderBy: {field: PUSHED_AT, direction: DESC}) {
              nodes {
                languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
                  edges {
                    size
                    node { name }
                  }
                }
              }
            }
          }
        }
        '''
        lres = graphql_query(lang_query, profile_token)
        if lres and lres.get("data", {}).get("viewer"):
            totals: dict[str, int] = {}
            for repo in lres["data"]["viewer"]["repositories"]["nodes"]:
                for edge in repo.get("languages", {}).get("edges", []):
                    name = edge["node"]["name"]
                    totals[name] = totals.get(name, 0) + int(edge["size"])
            if totals:
                top = sorted(totals.items(), key=lambda kv: -kv[1])[:5]
                total_bytes = sum(v for _, v in top) or 1
                fallback_palette = ["#e6b450", "#87c38f", "#6cb6ff", "#e07a5f", "#b89cf0"]
                data["languages"] = [
                    (
                        name,
                        max(1, round(size * 100 / total_bytes)),
                        LANG_COLORS.get(name, fallback_palette[i % len(fallback_palette)]),
                    )
                    for i, (name, size) in enumerate(top)
                ]

    # Optional local preview override via env (never used in GitHub Actions)
    if not data["languages"] and os.environ.get("PREVIEW_LANGS"):
        fallback_palette = ["#6cb6ff", "#76d7c4", "#e6b450", "#e07a5f", "#b89cf0"]
        parsed_langs = []
        for i, item in enumerate(os.environ["PREVIEW_LANGS"].split(",")):
            name, pct_s = item.split(":")
            parsed_langs.append((name.strip(), int(pct_s), LANG_COLORS.get(name.strip(), fallback_palette[i % len(fallback_palette)])))
        data["languages"] = parsed_langs

    return data


def build_stats_svg(mode: str, data: dict[str, Any]) -> str:
    t = THEMES[mode]
    months: list[tuple[str, int]] = data["months"]
    weekdays: list[tuple[str, int]] = data["weekdays"]
    langs: list[tuple[str, int, str]] = data["languages"]

    has_langs = len(langs) > 0
    height = 248 if has_langs else 196

    # --- Left panel: 12-Month Segmented Pixel Equalizer (x=34..518) ---
    eq_x = 34
    eq_bottom = 152
    col_w = 28
    col_step = 40
    max_bricks = 11
    brick_h = 5
    brick_step = 7

    max_m = max((cnt for _, cnt in months), default=1) or 1
    eq_parts: list[str] = []

    for i, (label, cnt) in enumerate(months):
        cx = eq_x + i * col_step
        filled = 0 if cnt == 0 else max(1, round((cnt / max_m) * max_bricks))
        is_peak = cnt == max_m and cnt > 0

        for b in range(max_bricks):
            by = eq_bottom - (b + 1) * brick_step
            if b < filled:
                frac = (b + 1) / max_bricks
                if is_peak and b == filled - 1:
                    col = t["bar_peak"]
                elif frac >= 0.65:
                    col = t["bar_high"]
                elif frac >= 0.35:
                    col = t["bar_mid"]
                else:
                    col = t["bar_low"]
            else:
                col = t["bar_track"]
            eq_parts.append(f'<rect x="{cx}" y="{by}" width="{col_w}" height="{brick_h}" fill="{col}"/>')

        # Month label below column
        lbl_cls = "mlbl-peak" if is_peak else "mlbl"
        eq_parts.append(f'<text x="{cx + col_w // 2}" y="{eq_bottom + 14}" text-anchor="middle" class="{lbl_cls}">{label}</text>')

    # --- Right panel: 7-Day Weekly Cadence Bars (x=554..786) ---
    wd_x = 554
    wd_y = 75
    wd_row_step = 13
    wd_bar_x = 590
    wd_max_bricks = 16
    wd_brick_w = 9
    wd_brick_step = 12
    wd_brick_h = 7

    max_w = max((cnt for _, cnt in weekdays), default=1) or 1
    wd_parts: list[str] = []

    for i, (day_lbl, cnt) in enumerate(weekdays):
        ry = wd_y + i * wd_row_step
        filled = 0 if cnt == 0 else max(1, round((cnt / max_w) * wd_max_bricks))
        is_peak = cnt == max_w and cnt > 0
        lbl_cls = "mlbl-peak" if is_peak else "mlbl"
        wd_parts.append(f'<text x="{wd_x}" y="{ry + 7}" class="{lbl_cls}">{day_lbl}</text>')

        for b in range(wd_max_bricks):
            bx = wd_bar_x + b * wd_brick_step
            if b < filled:
                col = t["rhythm_peak"] if is_peak else t["rhythm_fill"]
            else:
                col = t["bar_track"]
            wd_parts.append(f'<rect x="{bx}" y="{ry}" width="{wd_brick_w}" height="{wd_brick_h}" fill="{col}"/>')

    # --- Optional Bottom Strip: Byte-Weighted Top Languages ---
    lang_section = ""
    if has_langs:
        bar_x = 34
        bar_y = 198
        bar_w = 752
        bar_h = 8
        cur_x = bar_x
        bar_parts: list[str] = []
        leg_parts: list[str] = []
        total_pct = sum(p for _, p, _ in langs) or 100
        for idx, (name, pct, color) in enumerate(langs):
            seg_w = (bar_x + bar_w - cur_x) if idx == len(langs) - 1 else max(12, round(bar_w * pct / total_pct))
            gap = 2 if idx < len(langs) - 1 else 0
            bar_parts.append(
                f'<rect x="{cur_x}" y="{bar_y}" width="{max(2, seg_w - gap)}" height="{bar_h}" fill="{color}"/>'
            )
            cur_x += seg_w
            lx = bar_x + idx * 150
            ly = 228
            leg_parts.append(
                f'<rect x="{lx}" y="{ly - 8}" width="7" height="7" fill="{color}"/>'
                f'<text x="{lx + 12}" y="{ly}" class="leg">{name} <tspan fill="{t["text_dim"]}">{pct}%</tspan></text>'
            )
        lang_section = f'''
  <line x1="34" y1="184" x2="786" y2="184" stroke="{t["border_soft"]}" stroke-width="1"/>
  <g shape-rendering="crispEdges">
    {"".join(bar_parts)}
    {"".join(leg_parts)}
  </g>'''

    summary = (
        f'{data["total_contributions"]:,} TOTAL  ·  '
        f'{data["active_days"]} ACTIVE  ·  '
        f'{data["best_streak"]}D BEST'
    )

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="{height}" viewBox="0 0 820 {height}" role="img" aria-label="Activity Pulse and Languages for cwayr">
  <style>
    .kicker {{ font: 600 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["accent"]}; letter-spacing: 1.4px; }}
    .submeta {{ font: 500 10px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; letter-spacing: 0.7px; }}
    .mlbl {{ font: 500 9.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; letter-spacing: 0.5px; }}
    .mlbl-peak {{ font: 600 9.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["accent"]}; letter-spacing: 0.5px; }}
    .leg {{ font: 400 11px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_muted"]}; }}
  </style>

  <rect x="0.5" y="0.5" width="819" height="{height - 1}" rx="10" fill="{t["bg_card"]}" stroke="{t["border"]}"/>

  <g shape-rendering="crispEdges">
    {corner_pixels(820, height, t["accent"])}
  </g>

  <!-- Header row -->
  <text x="34" y="34" class="kicker">MONTHLY PULSE</text>
  <text x="514" y="34" text-anchor="end" class="submeta">{summary}</text>
  <text x="554" y="34" class="kicker">WEEKLY RHYTHM</text>
  <line x1="34" y1="46" x2="786" y2="46" stroke="{t["border_soft"]}" stroke-width="1"/>

  <!-- Vertical divider between monthly pulse and weekly rhythm -->
  <line x1="532" y1="62" x2="532" y2="168" stroke="{t["border_soft"]}" stroke-width="1"/>

  <!-- Left: 12-Month segmented pixel equalizer -->
  <g shape-rendering="crispEdges">
    {"".join(eq_parts)}
  </g>

  <!-- Right: 7-Day weekly cadence -->
  <g shape-rendering="crispEdges">
    {"".join(wd_parts)}
  </g>{lang_section}
</svg>
'''


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    activity = fetch_activity_data("cwayr")

    for mode in ("dark", "light"):
        (ASSETS / f"banner-{mode}.svg").write_text(build_banner_svg(mode), encoding="utf-8")
        (ASSETS / f"stats-{mode}.svg").write_text(build_stats_svg(mode, activity), encoding="utf-8")

    print(
        f"Generated assets — "
        f"{activity['total_contributions']} contribs, {len(activity['languages'])} langs"
    )


if __name__ == "__main__":
    main()
