#!/usr/bin/env python3
"""
Generate dark/light SVG assets for cwayr's GitHub profile README:
  1. Lo-fi pixel hero banner (assets/banner-dark.svg, assets/banner-light.svg)
  2. Lo-fi pixel contribution heatmap & stats card (assets/stats-dark.svg, assets/stats-light.svg)
     - Uses PROFILE_TOKEN (if configured) to include private-repo top languages by byte count
     - Uses GITHUB_TOKEN (or local `gh` CLI) for the 52-week contribution calendar (incl. private contribs)
  3. Daily newspaper-style 5x5 pixel nonogram (assets/puzzle-{dark,light}.svg
     and assets/puzzle-solution-{dark,light}.svg)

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
        "accent_soft": "#3a3428",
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
        "grid_empty": "#151a23",
        "grid_line": "#2e3748",
        "grid_fill": "#e6b450",
        "grid_fill_hi": "#f2cc7e",
        "star": "#f0dca8",
        "moon": "#f2d28b",
        "lamp_glow": "#e6b450",
        "heat": ["#232a38", "#4d4129", "#7d6432", "#b3893c", "#e6b450"],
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
        "accent_soft": "#efe2cf",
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
        "grid_empty": "#f4efe6",
        "grid_line": "#cfc6b8",
        "grid_fill": "#2c2a29",
        "grid_fill_hi": "#4a4642",
        "star": "#ffffff",
        "moon": "#e6b450",
        "lamp_glow": "#e6b450",
        "heat": ["#ede6da", "#e5cfa8", "#d8ab6a", "#c87d32", "#9e5819"],
    },
}

LANG_COLORS: dict[str, str] = {
    "TypeScript": "#6cb6ff",
    "Go": "#76d7c4",
    "Python": "#e6b450",
    "JavaScript": "#f2cc7e",
    "Rust": "#e07a5f",
    "Svelte": "#e07a5f",
    "Lua": "#b89cf0",
    "Shell": "#87c38f",
    "HTML": "#d98880",
    "CSS": "#85c1e9",
}

# ---------------------------------------------------------------------------
# Curated Library of 5x5 Pixel Nonograms (verified uniquely solvable)
# ---------------------------------------------------------------------------
PUZZLES: list[tuple[str, str, list[str]]] = [
    ("Coffee Mug", "Brew", [
        ".##..",
        "#####",
        "####.",
        "#####",
        ".###.",
    ]),
    ("Floppy Disk", "Retro", [
        "####.",
        "##.##",
        "#####",
        "#...#",
        "#####",
    ]),
    ("Heart", "Cozy", [
        ".#.#.",
        "#####",
        "#####",
        ".###.",
        "..#..",
    ]),
    ("Potted Plant", "Desk", [
        "..#..",
        ".###.",
        "..#..",
        ".###.",
        ".###.",
    ]),
    ("Keycap", "Gear", [
        ".###.",
        "#####",
        "##.##",
        "#####",
        "#####",
    ]),
    ("Crescent Moon", "Night", [
        "..###",
        ".##..",
        "##...",
        ".##..",
        "..###",
    ]),
    ("Pine Tree", "Trail", [
        "..#..",
        ".###.",
        "#####",
        ".###.",
        "..#..",
    ]),
    ("Hourglass", "Time", [
        "#####",
        ".###.",
        "..#..",
        ".###.",
        "#####",
    ]),
    ("Space Invader", "Arcade", [
        ".#.#.",
        "#####",
        "##.##",
        "#####",
        "#.#.#",
    ]),
    ("Cat Face", "Cozy", [
        "#...#",
        "#####",
        "##.##",
        "#####",
        ".###.",
    ]),
    ("House", "Home", [
        "..#..",
        ".###.",
        "#####",
        "##.##",
        "##.##",
    ]),
    ("Umbrella", "Rain", [
        ".###.",
        "#####",
        "..#..",
        "..#..",
        ".##..",
    ]),
    ("Music Note", "Tune", [
        "..###",
        "..#..",
        "..#..",
        "###..",
        "###..",
    ]),
    ("Crown", "Arcade", [
        "#.#.#",
        "#####",
        "#####",
        "#####",
        ".....",
    ]),
    ("Gemstone", "Pixel", [
        ".###.",
        "#####",
        "#####",
        ".###.",
        "..#..",
    ]),
    ("Desk Lamp", "Desk", [
        ".###.",
        "#####",
        "..#..",
        "..#..",
        ".###.",
    ]),
    ("Trophy", "Arcade", [
        "#####",
        "#####",
        ".###.",
        "..#..",
        ".###.",
    ]),
    ("Sailboat", "Coast", [
        "..#..",
        "..##.",
        ".###.",
        "#####",
        ".###.",
    ]),
    ("Smiley", "Cozy", [
        ".#.#.",
        ".#.#.",
        ".....",
        "#...#",
        ".###.",
    ]),
    ("Ghost", "Arcade", [
        ".###.",
        "#####",
        "##.##",
        "#####",
        "#.#.#",
    ]),
    ("Campfire", "Trail", [
        "..#..",
        ".###.",
        "#####",
        "#...#",
        ".###.",
    ]),
    ("Envelope", "Mail", [
        "#####",
        "##.##",
        "#.#.#",
        "#...#",
        "#####",
    ]),
    ("Arrow", "Code", [
        "..#..",
        "...#.",
        "#####",
        "...#.",
        "..#..",
    ]),
    ("Bell", "Sound", [
        "..#..",
        ".###.",
        ".###.",
        "#####",
        "..#..",
    ]),
    ("Cupcake", "Cozy", [
        "..#..",
        ".###.",
        "#####",
        ".###.",
        ".###.",
    ]),
    ("Padlock", "Cloud", [
        ".###.",
        ".#.#.",
        "#####",
        "##.##",
        "#####",
    ]),
    ("Rocket", "Space", [
        "..#..",
        ".###.",
        ".###.",
        "#####",
        "#.#.#",
    ]),
    ("Gamepad", "Game", [
        ".....",
        ".###.",
        "#####",
        "##.##",
        "#...#",
    ]),
]


def line_clues(line: list[int]) -> list[int]:
    clues: list[int] = []
    run = 0
    for cell in line:
        if cell:
            run += 1
        elif run:
            clues.append(run)
            run = 0
    if run:
        clues.append(run)
    return clues or [0]


def grid_to_matrix(grid: list[str]) -> list[list[int]]:
    return [[1 if ch == "#" else 0 for ch in row] for row in grid]


def get_clues(grid: list[str]) -> tuple[list[list[int]], list[list[int]]]:
    mat = grid_to_matrix(grid)
    rows = [line_clues(r) for r in mat]
    cols = [line_clues([mat[r][c] for r in range(5)]) for c in range(5)]
    return rows, cols


def count_solutions(row_clues: list[list[int]], col_clues: list[list[int]]) -> int:
    """Exact backtracking solver to verify a 5x5 nonogram has a unique solution."""
    valid_rows: list[list[list[int]]] = []
    for rc in row_clues:
        matches = []
        for mask in range(32):
            bits = [(mask >> (4 - i)) & 1 for i in range(5)]
            if line_clues(bits) == rc:
                matches.append(bits)
        valid_rows.append(matches)

    sols = 0
    chosen: list[list[int]] = []

    def backtrack(r: int) -> None:
        nonlocal sols
        if sols > 1:
            return
        if r == 5:
            for c in range(5):
                if line_clues([chosen[i][c] for i in range(5)]) != col_clues[c]:
                    return
            sols += 1
            return
        for cand in valid_rows[r]:
            chosen.append(cand)
            backtrack(r + 1)
            chosen.pop()

    backtrack(0)
    return sols


def select_daily_puzzle(today: dt.date) -> tuple[int, str, str, list[str]]:
    epoch = dt.date(2026, 1, 1)
    day_num = max(1, (today - epoch).days + 1)
    idx = (day_num - 1) % len(PUZZLES)
    title, category, grid = PUZZLES[idx]
    return day_num, title, category, grid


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
# 2. Lo-Fi Pixel Contribution Heatmap & Activity Card (820 x 194 or 244)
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

    # Local fallback using authenticated `gh` CLI if available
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
    """Return (active_days, current_streak, best_streak) from chronological contributionDays."""
    active_days = sum(1 for d in days if d.get("contributionCount", 0) > 0)
    best = 0
    run = 0
    for d in days:
        if d.get("contributionCount", 0) > 0:
            run += 1
            best = max(best, run)
        else:
            run = 0

    # Current streak: count backwards from today (allowing today to be 0 if yesterday had contribs)
    cur = 0
    idx = len(days) - 1
    if idx >= 0 and days[idx].get("contributionCount", 0) == 0:
        idx -= 1
    while idx >= 0 and days[idx].get("contributionCount", 0) > 0:
        cur += 1
        idx -= 1

    return active_days, cur, best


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
        "weeks": [],
        "active_days": 0,
        "current_streak": 0,
        "best_streak": 0,
        "languages": [],  # Populated with private+public byte counts when PROFILE_TOKEN is set
    }

    res = graphql_query(cal_query, token)
    if res and res.get("data", {}).get("user"):
        cal = res["data"]["user"]["contributionsCollection"]["contributionCalendar"]
        weeks = cal.get("weeks", [])
        data["total_contributions"] = cal.get("totalContributions", 0)
        data["weeks"] = weeks
        flat_days = [d for w in weeks for d in w.get("contributionDays", [])]
        active, cur, best = compute_streaks(flat_days)
        data["active_days"] = active
        data["current_streak"] = cur
        data["best_streak"] = best

    # Fetch accurate byte-weighted languages across ALL owned repos (incl. private)
    # when PROFILE_TOKEN is available.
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

    return data


def heat_level(count: int, max_count: int) -> int:
    if count <= 0:
        return 0
    if max_count <= 4:
        return min(4, count)
    ratio = count / max_count
    if ratio <= 0.15:
        return 1
    if ratio <= 0.35:
        return 2
    if ratio <= 0.65:
        return 3
    return 4


def build_stats_svg(mode: str, data: dict[str, Any]) -> str:
    t = THEMES[mode]
    heat = t["heat"]
    weeks: list[dict[str, Any]] = data["weeks"][-52:] if data["weeks"] else []
    langs: list[tuple[str, int, str]] = data["languages"]

    has_langs = len(langs) > 0
    height = 266 if has_langs else 210

    # Build 52-week lo-fi pixel heatmap (52 cols x 7 rows)
    cell = 11
    step = 14
    grid_w = max(1, len(weeks)) * step - (step - cell)
    grid_x = (820 - grid_w) // 2
    grid_y = 64

    all_counts = [
        d.get("contributionCount", 0)
        for w in weeks
        for d in w.get("contributionDays", [])
    ]
    # Use 95th-percentile-like cap so one massive import day doesn't wash out the rest
    nonzero = sorted(c for c in all_counts if c > 0)
    max_c = nonzero[int(len(nonzero) * 0.92)] if nonzero else 4

    cells_svg: list[str] = []
    for wi, week in enumerate(weeks):
        x = grid_x + wi * step
        for day in week.get("contributionDays", []):
            wd = int(day.get("weekday", 0))
            cnt = int(day.get("contributionCount", 0))
            lvl = heat_level(cnt, max_c)
            y = grid_y + wd * step
            cells_svg.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{heat[lvl]}"/>'
            )

    # Legend (Less [][][][][] More) aligned right on header row
    legend_x = 678
    legend_y = 26
    legend_parts = [f'<text x="{legend_x - 8}" y="{legend_y + 9}" text-anchor="end" class="tiny">LESS</text>']
    for i, col in enumerate(heat):
        legend_parts.append(f'<rect x="{legend_x + i * 13}" y="{legend_y}" width="10" height="10" fill="{col}"/>')
    legend_parts.append(f'<text x="{legend_x + 5 * 13 + 6}" y="{legend_y + 9}" class="tiny">MORE</text>')

    # Optional private+public Top Languages strip at bottom when PROFILE_TOKEN is configured
    lang_section = ""
    if has_langs:
        bar_x = 34
        bar_y = 216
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
            ly = 246
            leg_parts.append(
                f'<rect x="{lx}" y="{ly - 8}" width="7" height="7" fill="{color}"/>'
                f'<text x="{lx + 12}" y="{ly}" class="leg">{name} <tspan fill="{t["text_dim"]}">{pct}%</tspan></text>'
            )
        lang_section = f'''
  <line x1="34" y1="202" x2="786" y2="202" stroke="{t["border_soft"]}" stroke-width="1"/>
  <g shape-rendering="crispEdges">
    {"".join(bar_parts)}
    {"".join(leg_parts)}
  </g>'''

    total_str = f"{data['total_contributions']:,}"
    active_str = str(data["active_days"])
    cur_str = f"{data['current_streak']}d"
    best_str = f"{data['best_streak']}d"

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="{height}" viewBox="0 0 820 {height}" role="img" aria-label="Contribution Activity for cwayr">
  <style>
    .kicker {{ font: 600 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["accent"]}; letter-spacing: 1.4px; }}
    .tiny {{ font: 500 9.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; letter-spacing: 0.8px; }}
    .stat-val {{ font: 600 13px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text"]}; }}
    .stat-lbl {{ font: 500 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; letter-spacing: 0.6px; }}
    .leg {{ font: 400 11px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_muted"]}; }}
  </style>

  <rect x="0.5" y="0.5" width="819" height="{height - 1}" rx="10" fill="{t["bg_card"]}" stroke="{t["border"]}"/>

  <g shape-rendering="crispEdges">
    {corner_pixels(820, height, t["accent"])}
  </g>

  <!-- Header bar -->
  <text x="34" y="35" class="kicker">ACTIVITY  ·  LAST 52 WEEKS</text>
  <g shape-rendering="crispEdges">
    {"".join(legend_parts)}
  </g>
  <line x1="34" y1="48" x2="786" y2="48" stroke="{t["border_soft"]}" stroke-width="1"/>

  <!-- 52-week lo-fi pixel contribution heatmap -->
  <g shape-rendering="crispEdges">
    {"".join(cells_svg)}
  </g>

  <!-- Compact metrics footer row -->
  <text x="34" y="186" class="stat-val">{total_str} <tspan class="stat-lbl">CONTRIBUTIONS</tspan></text>
  <text x="274" y="186" class="stat-val">{active_str} <tspan class="stat-lbl">ACTIVE DAYS</tspan></text>
  <text x="480" y="186" class="stat-val">{cur_str} <tspan class="stat-lbl">CURRENT STREAK</tspan></text>
  <text x="786" y="186" text-anchor="end" class="stat-val">{best_str} <tspan class="stat-lbl">BEST STREAK</tspan></text>{lang_section}
</svg>
'''


# ---------------------------------------------------------------------------
# 3. Daily Newspaper-Style 5x5 Pixel Nonogram SVG (820 x 244)
# ---------------------------------------------------------------------------
def build_puzzle_svg(
    mode: str,
    day_num: int,
    today: dt.date,
    title: str,
    category: str,
    grid: list[str],
    solved: bool = False,
) -> str:
    t = THEMES[mode]
    row_clues, col_clues = get_clues(grid)
    mat = grid_to_matrix(grid)
    date_str = today.strftime("%b %d, %Y").upper()

    if not solved:
        cell = 26
        grid_x = 576
        grid_y = 88

        parts: list[str] = []

        for c in range(5):
            clues = col_clues[c]
            cx = grid_x + c * cell + cell // 2
            for idx, num in enumerate(reversed(clues)):
                cy = grid_y - 10 - idx * 14
                parts.append(f'<text x="{cx}" y="{cy}" text-anchor="middle" class="clue">{num}</text>')

        for r in range(5):
            clue_text = " ".join(str(n) for n in row_clues[r])
            ry = grid_y + r * cell + 17
            parts.append(f'<text x="{grid_x - 12}" y="{ry}" text-anchor="end" class="clue">{clue_text}</text>')

        for r in range(5):
            for c in range(5):
                x = grid_x + c * cell
                y = grid_y + r * cell
                parts.append(
                    f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" '
                    f'fill="{t["grid_empty"]}" stroke="{t["grid_line"]}" stroke-width="1"/>'
                )
        parts.append(
            f'<rect x="{grid_x}" y="{grid_y}" width="{cell * 5}" height="{cell * 5}" '
            f'fill="none" stroke="{t["text_muted"]}" stroke-width="1.5"/>'
        )

        return f'''<svg xmlns="http://www.w3.org/2000/svg" width="820" height="244" viewBox="0 0 820 244" role="img" aria-label="The Daily Pixel No. {day_num:03d} — 5x5 Nonogram">
  <style>
    .kicker {{ font: 600 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["accent"]}; letter-spacing: 1.4px; }}
    .issue {{ font: 500 10.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; letter-spacing: 0.8px; }}
    .headline {{ font: 600 20px Georgia, "Times New Roman", serif; fill: {t["text"]}; }}
    .body {{ font: 400 13px -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; fill: {t["text_muted"]}; }}
    .hint {{ font: 500 11.5px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; }}
    .clue {{ font: 600 12px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text"]}; }}
  </style>

  <rect x="0.5" y="0.5" width="819" height="243" rx="10" fill="{t["bg_card"]}" stroke="{t["border"]}"/>

  <g shape-rendering="crispEdges">
    {corner_pixels(820, 244, t["accent"])}
  </g>

  <text x="34" y="34" class="kicker">THE DAILY PIXEL  ·  5×5 NONOGRAM</text>
  <text x="786" y="34" text-anchor="end" class="issue">NO. {day_num:03d}  ·  {date_str}</text>
  <line x1="34" y1="46" x2="786" y2="46" stroke="{t["border_soft"]}" stroke-width="1"/>

  <text x="34" y="88" class="headline">Today&apos;s Pocket Puzzle</text>
  <text x="34" y="114" class="body">Each number marks a contiguous run of filled pixels</text>
  <text x="34" y="134" class="body">in that row or column. Solve the 5×5 grid to reveal</text>
  <text x="34" y="154" class="body">today&apos;s hidden pixel sprite.</text>

  <rect x="34" y="176" width="176" height="26" rx="5" fill="{t["bg_elevated"]}" stroke="{t["border_soft"]}"/>
  <text x="46" y="193" class="hint">THEME: {category.upper()}</text>

  <text x="34" y="224" class="hint">Rotates daily via GitHub Actions · Expand below for answer</text>

  <g shape-rendering="crispEdges">
    {"".join(parts)}
  </g>
</svg>
'''

    # Solved compact reveal card (360 x 144)
    cell = 20
    grid_x = 24
    grid_y = 22
    cells: list[str] = []
    for r in range(5):
        for c in range(5):
            x = grid_x + c * cell
            y = grid_y + r * cell
            if mat[r][c]:
                cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{t["grid_fill"]}" stroke="{t["bg_card"]}" stroke-width="1"/>')
                cells.append(f'<rect x="{x + 2}" y="{y + 2}" width="4" height="4" fill="{t["grid_fill_hi"]}" fill-opacity="0.5"/>')
            else:
                cells.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" fill="{t["grid_empty"]}" stroke="{t["border_soft"]}" stroke-width="1"/>')

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="360" height="144" viewBox="0 0 360 144" role="img" aria-label="Solution for Daily Pixel No. {day_num:03d}: {title}">
  <style>
    .kicker {{ font: 600 10px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["accent"]}; letter-spacing: 1.2px; }}
    .ans {{ font: 600 18px Georgia, "Times New Roman", serif; fill: {t["text"]}; }}
    .meta {{ font: 500 11px ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; fill: {t["text_dim"]}; }}
  </style>

  <rect x="0.5" y="0.5" width="359" height="143" rx="10" fill="{t["bg_card"]}" stroke="{t["border"]}"/>

  <g shape-rendering="crispEdges">
    {"".join(cells)}
    <rect x="{grid_x}" y="{grid_y}" width="{cell * 5}" height="{cell * 5}" fill="none" stroke="{t["border"]}" stroke-width="1.5"/>
  </g>

  <text x="148" y="50" class="kicker">NO. {day_num:03d} · SOLUTION</text>
  <text x="148" y="78" class="ans">{title}</text>
  <text x="148" y="102" class="meta">Category: {category}</text>
  <text x="148" y="120" class="meta">{date_str}</text>
</svg>
'''


def verify_all_puzzles() -> None:
    ambiguous = []
    for title, _, grid in PUZZLES:
        assert len(grid) == 5 and all(len(r) == 5 for r in grid), f"Invalid grid size for {title}"
        rc, cc = get_clues(grid)
        sols = count_solutions(rc, cc)
        if sols != 1:
            ambiguous.append((title, sols))
    if ambiguous:
        raise ValueError(f"Non-unique puzzles found: {ambiguous}")


def main() -> None:
    verify_all_puzzles()
    ASSETS.mkdir(parents=True, exist_ok=True)

    today = dt.datetime.now(dt.timezone.utc).date()
    day_num, title, category, grid = select_daily_puzzle(today)
    activity = fetch_activity_data("cwayr")

    for mode in ("dark", "light"):
        (ASSETS / f"banner-{mode}.svg").write_text(build_banner_svg(mode), encoding="utf-8")
        (ASSETS / f"stats-{mode}.svg").write_text(build_stats_svg(mode, activity), encoding="utf-8")
        (ASSETS / f"puzzle-{mode}.svg").write_text(
            build_puzzle_svg(mode, day_num, today, title, category, grid, solved=False),
            encoding="utf-8",
        )
        (ASSETS / f"puzzle-solution-{mode}.svg").write_text(
            build_puzzle_svg(mode, day_num, today, title, category, grid, solved=True),
            encoding="utf-8",
        )

    print(
        f"Generated assets for {today.isoformat()} — "
        f"Activity: {activity['total_contributions']} contribs, {len(activity['languages'])} langs | "
        f"Daily Pixel #{day_num:03d}: {title} ({category})"
    )


if __name__ == "__main__":
    main()
