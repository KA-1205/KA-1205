#!/usr/bin/env python3
"""
GitHub Profile Animated SVG Card Generator
Generates all 12 animated SVG card sections into profile/cards/ for a GitHub
USERNAME/USERNAME profile README.

Constraints enforced:
- Zero JavaScript in any SVG (only inline <style> CSS keyframes & SMIL).
- Fonts (Bricolage Grotesque 500/700/800 + Fragment Mono from @fontsource)
  subset with fontTools to exact per-card glyphs and embedded as base64 WOFF.
- Exact text width measurement from each font's hmtx table.
- Brand logos from simple-icons path data in profile/icons.json.
- Every XML special char (&, <, >) escaped.
- Animations disabled under prefers-reduced-motion AND STATIC=1 env mode.
- Live GitHub GraphQL API + achievements scraper + avatar fetcher with clearly
  labelled sample data fallback.
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import io
import json
import math
import os
import random
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from fontTools import subset as ft_subset
from fontTools.ttLib import TTFont
from PIL import Image, ImageDraw

# =============================================================================
# 1. PROFILE CONFIGURATION (Edit with your real details)
# =============================================================================

PROFILE: dict[str, Any] = {
    "name": "Kartik Arora",
    "username": os.environ.get("GITHUB_USERNAME", "KA-1205"),
    "roles": [
        "AI/ML Undergraduate · VIPS-TC",
        "Multi-Agent & Market-Clearing Systems",
        "Python & FastAPI Backend Builder",
        "Fraud Detection & Edge RAG",
    ],
    "location": "Delhi, India",
    "college": "B.Tech AI & ML · VIPS-TC, Delhi (2025–Present)",
    "learning": "Multi-Agent Systems, GNNs, Edge RAG & Fintech",
    "status": "building AI systems",
    "email": "kartikarora.1205@outlook.com",
    "chat_qa": [
        ("What do you focus on building?",
         "Multi-agent systems, market-clearing engines, and self-diagnosing fraud pipelines"),
        ("What's your academic and hackathon track?",
         "B.Tech AI & ML at VIPS-TC (2025–Present) · Top 1% Code Cubicle 6.0 · Top 1.1% HackIndia"),
        ("What's your core engineering stack?",
         "Python, PyTorch, XGBoost, FastAPI, Qdrant & Ollama on backend; TypeScript & React on frontend"),
        ("Best way to see your work or reach out?",
         "kartikarora.vercel.app or linkedin.com/in/ka1205 — open to AI/ML and backend roles"),
    ],
    "orbit_icons": [
        "python", "pytorch", "fastapi", "typescript",
        "react", "docker", "postgresql", "git",
    ],
    "tech_rings": [
        {
            "title": "Languages & core",
            "color": "#58A6FF",
            "dir": 1,
            "dur": 24,
            "tools": [
                "python", "typescript", "c", "sql", "javascript", "bash",
            ],
        },
        {
            "title": "ML, agents & APIs",
            "color": "#79C0FF",
            "dir": -1,
            "dur": 28,
            "tools": [
                "pytorch", "xgboost", "fastapi", "qdrant", "ollama", "googlegemini",
            ],
        },
        {
            "title": "Web, data & infra",
            "color": "#3FB950",
            "dir": 1,
            "dur": 26,
            "tools": [
                "react", "nextdotjs", "postgresql", "supabase", "docker", "googlecloud",
            ],
        },
    ],
    "cp": [
        {
            "id": "leetcode",
            "name": "LeetCode",
            "handle": "ka-1205",
            "metric": "10 solved",
            "sub": "5 Easy · 4 Medium · 1 Hard",
            "progress": 0.25,
            "bg": "#58A6FF",
            "url": "https://leetcode.com/u/ka-1205/",
            "sample": False,
        },
        {
            "id": "hackathon",
            "name": "Hackathons",
            "handle": "4 national & global shortlists",
            "metric": "Top 1%",
            "sub": "Code Cubicle 6.0 · HackIndia · FAR AWAY · SIH 2026",
            "progress": 0.92,
            "bg": "#7E8594",
            "url": "https://kartikarora.vercel.app/#recognition",
            "sample": False,
        },
    ],
    "projects": [
        {
            "repo": "Ex-Vero",
            "metric": "50/50 crash recovery",
            "desc": "Offline-first edge memory with hybrid dense + BM25 search, Qdrant sync, and N-way conflict resolution in 296 MB RAM.",
            "lang": "Python",
            "lang_color": "#3776AB",
            "tech": ["fastapi", "docker", "react"],
            "bg": "#58A6FF",
            "url": "https://github.com/KA-1205/Ex-Vero",
            "sample": False,
        },
        {
            "repo": "Panchnama",
            "metric": "Top 1.1% · HackIndia",
            "desc": "Tamper-evident NGO field evidence platform with Ed25519 capture signing, PostGIS search, and PyTorch change detection.",
            "lang": "TypeScript",
            "lang_color": "#3178C6",
            "tech": ["python", "react", "postgresql"],
            "bg": "#7E8594",
            "url": "https://github.com/KA-1205/Panchnama",
            "sample": False,
        },
        {
            "repo": "prometheus",
            "metric": "8 AMLSim typologies",
            "desc": "Closed-loop fraud detector combining XGBoost + PyG GNN with SHAP miss diagnosis and bounded retraining.",
            "lang": "Python",
            "lang_color": "#3776AB",
            "tech": ["fastapi", "pytorch", "docker"],
            "bg": "#3FB950",
            "url": "https://github.com/KA-1205/prometheus",
            "sample": False,
        },
        {
            "repo": "SIH-2026",
            "metric": "SIH internal select",
            "desc": "Sanchar Sanganaka — AI threat detection for unidirectional IP traffic with ML pipeline and live dashboard.",
            "lang": "TypeScript",
            "lang_color": "#3178C6",
            "tech": ["python", "bash", "react"],
            "bg": "#8B949E",
            "url": "https://github.com/KA-1205/SIH-2026",
            "sample": False,
        },
    ],
    "links": [
        {"id": "github", "label": "GitHub", "accent": "#58A6FF", "url": "https://github.com/KA-1205"},
        {"id": "portfolio", "label": "Portfolio", "accent": "#8B949E", "url": "https://kartikarora.vercel.app/"},
        {"id": "linkedin", "label": "LinkedIn", "accent": "#3FB950", "url": "https://www.linkedin.com/in/ka1205/"},
        {"id": "resume", "label": "Resume", "accent": "#7E8594", "url": "https://kartikarora.vercel.app/assets/Kartik-Arora-Resume.pdf"},
        {"id": "gmail", "label": "Email", "accent": "#58A6FF", "url": "mailto:kartikarora.1205@outlook.com"},
        {"id": "leetcode", "label": "LeetCode", "accent": "#8B949E", "url": "https://leetcode.com/u/ka-1205/"},
    ],
}

# =============================================================================
# 2. DESIGN TOKENS & CONSTANTS
# =============================================================================

STATIC = os.environ.get("STATIC", "0").strip() == "1"

BG = "#0D1117"
SURFACE = "#161B22"
BORDER = "#30363D"
TEXT = "#C9D1D9"
MUTED = "#8B949E"

TANGERINE = "#58A6FF"
BUTTER = "#C9D1D9"
SAGE = "#3FB950"
BLUSH = "#79C0FF"

HEAT = ["#161B22", "#0E4429", "#006D32", "#26A641", "#39D353", "#7EE787"]
LANG_PALETTE = ["#58A6FF", "#3FB950", "#C9D1D9", "#79C0FF", "#6E7681", "#484F58"]

ROOT_DIR = Path(__file__).resolve().parent
CARDS_DIR = ROOT_DIR / "cards"
FONTS_DIR = ROOT_DIR / "fonts"
ICONS_PATH = ROOT_DIR / "icons.json"

with open(ICONS_PATH, "r", encoding="utf-8") as _f:
    ICONS: dict[str, dict[str, str]] = json.load(_f)


def esc(s: Any) -> str:
    return xml_escape(str(s), {'"': "&quot;", "'": "&#39;"})


def darken_if_light(hex_color: str, threshold: float = 0.62, factor: float = 0.52) -> str:
    """Darken very light brand colors so icons remain crisp on glossy cream balls."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return "#2A2C30"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    if lum > threshold:
        r = int(r * factor)
        g = int(g * factor)
        b = int(b * factor)
    return f"#{r:02X}{g:02X}{b:02X}"


def lighten_if_dark(hex_color: str, threshold: float = 0.25) -> str:
    """Lighten very dark brand colors for dark charcoal buttons."""
    h = hex_color.lstrip("#")
    if len(h) != 6:
        return TEXT
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    if lum < threshold:
        return TEXT
    return f"#{r:02X}{g:02X}{b:02X}"


def fmt_num(n: int) -> str:
    if n >= 1_000_000:
        return f"{n / 1_000_000:.1f}M"
    if n >= 10_000:
        return f"{n / 1_000:.1f}k"
    return f"{n:,}"


# =============================================================================
# 3. FONT ENGINE (fontTools WOFF subsetting + hmtx exact measurement)
# =============================================================================

FONT_SPECS = {
    "sans500": {
        "family": "Bricolage Grotesque",
        "weight": 500,
        "fontsource_url": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-500-normal.woff",
        "local_name": "bricolage-grotesque-latin-500-normal.woff",
        "node_rel": "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-500-normal.woff",
        "fallbacks": [
            "/usr/share/fonts/opentype/inter/Inter-Medium.otf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ],
    },
    "sans700": {
        "family": "Bricolage Grotesque",
        "weight": 700,
        "fontsource_url": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-700-normal.woff",
        "local_name": "bricolage-grotesque-latin-700-normal.woff",
        "node_rel": "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-700-normal.woff",
        "fallbacks": [
            "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
    },
    "sans800": {
        "family": "Bricolage Grotesque",
        "weight": 800,
        "fontsource_url": "https://cdn.jsdelivr.net/npm/@fontsource/bricolage-grotesque@5.1.0/files/bricolage-grotesque-latin-800-normal.woff",
        "local_name": "bricolage-grotesque-latin-800-normal.woff",
        "node_rel": "node_modules/@fontsource/bricolage-grotesque/files/bricolage-grotesque-latin-800-normal.woff",
        "fallbacks": [
            "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ],
    },
    "mono400": {
        "family": "Fragment Mono",
        "weight": 400,
        "fontsource_url": "https://cdn.jsdelivr.net/npm/@fontsource/fragment-mono@5.1.0/files/fragment-mono-latin-400-normal.woff",
        "local_name": "fragment-mono-latin-400-normal.woff",
        "node_rel": "node_modules/@fontsource/fragment-mono/files/fragment-mono-latin-400-normal.woff",
        "fallbacks": [
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
        ],
    },
}


class FontEngine:
    def __init__(self) -> None:
        self.paths: dict[str, Path] = {}
        self.fonts: dict[str, TTFont] = {}
        self.cmaps: dict[str, dict[int, str]] = {}
        self.hmtx: dict[str, dict[str, tuple[int, int]]] = {}
        self.upm: dict[str, int] = {}
        self._load_all()

    def _resolve_font(self, key: str, spec: dict[str, Any]) -> Path:
        FONTS_DIR.mkdir(parents=True, exist_ok=True)
        cached = FONTS_DIR / spec["local_name"]
        if cached.is_file() and cached.stat().st_size > 1000:
            return cached
        node_cand = ROOT_DIR.parent / spec["node_rel"]
        if node_cand.is_file():
            return node_cand
        # Try downloading @fontsource WOFF when online (e.g. GitHub Actions)
        if os.environ.get("OFFLINE_FONTS", "0") != "1":
            try:
                req = urllib.request.Request(
                    spec["fontsource_url"],
                    headers={"User-Agent": "github-profile-cards/1.0"},
                )
                with urllib.request.urlopen(req, timeout=5) as resp:
                    data = resp.read()
                if len(data) > 1000:
                    cached.write_bytes(data)
                    return cached
            except Exception:
                pass
        for fb in spec["fallbacks"]:
            p = Path(fb)
            if p.is_file():
                return p
        raise FileNotFoundError(f"No font file found for {key}")

    def _load_all(self) -> None:
        for key, spec in FONT_SPECS.items():
            path = self._resolve_font(key, spec)
            self.paths[key] = path
            tt = TTFont(str(path))
            self.fonts[key] = tt
            self.cmaps[key] = tt.getBestCmap() or {}
            self.hmtx[key] = tt["hmtx"].metrics
            self.upm[key] = tt["head"].unitsPerEm

    def measure(self, text: str, key: str, size: float) -> float:
        """Exact text advance width in px from the font's hmtx table."""
        cmap = self.cmaps[key]
        hmtx = self.hmtx[key]
        upm = self.upm[key]
        space_glyph = cmap.get(ord(" "))
        default_adv = hmtx[space_glyph][0] if space_glyph in hmtx else int(upm * 0.5)
        total = 0
        for ch in text:
            g = cmap.get(ord(ch))
            if g and g in hmtx:
                total += hmtx[g][0]
            else:
                total += default_adv
        return (total / upm) * size

    def wrap(self, text: str, key: str, size: float, max_w: float, max_lines: int = 2) -> list[str]:
        words = text.split()
        lines: list[str] = []
        cur = ""
        idx = 0
        while idx < len(words):
            w = words[idx]
            cand = f"{cur} {w}".strip()
            if self.measure(cand, key, size) <= max_w or not cur:
                cur = cand
                idx += 1
            else:
                if len(lines) == max_lines - 1:
                    # Truncate remaining text cleanly on final line
                    rem = " ".join([cur] + words[idx:])
                    while self.measure(rem.rstrip(".") + "…", key, size) > max_w and len(rem) > 4:
                        rem = rem[:-1].rstrip()
                    lines.append(rem.rstrip(".") + "…")
                    cur = ""
                    break
                lines.append(cur)
                cur = ""
        if cur:
            lines.append(cur)
        return lines[:max_lines]

    def subset_css(self, used: dict[str, set[str]]) -> str:
        """Subset each used font to exact characters and return @font-face CSS."""
        rules: list[str] = []
        for key, chars in used.items():
            if not chars:
                continue
            spec = FONT_SPECS[key]
            text_str = "".join(sorted(chars))
            font = TTFont(str(self.paths[key]))
            opts = ft_subset.Options()
            opts.flavor = "woff"
            opts.desubroutinize = True
            opts.hinting = False
            opts.layout_features = ["kern", "liga"]
            subsetter = ft_subset.Subsetter(options=opts)
            subsetter.populate(text=text_str)
            subsetter.subset(font)
            buf = io.BytesIO()
            font.save(buf)
            b64 = base64.b64encode(buf.getvalue()).decode("ascii")
            rules.append(
                f"@font-face{{font-family:'{spec['family']}';"
                f"font-weight:{spec['weight']};font-style:normal;"
                f"src:url('data:font/woff;base64,{b64}') format('woff');}}"
            )
        return "\n".join(rules)


FONTS = FontEngine()


class CardBuilder:
    """Helper that tracks characters per font for exact fontTools subsetting."""

    def __init__(self, width: int, height: int, title: str) -> None:
        self.w = width
        self.h = height
        self.title = title
        self.used: dict[str, set[str]] = {k: set() for k in FONT_SPECS}
        self.defs: list[str] = []
        self.css: list[str] = []
        self.body: list[str] = []

    def track(self, text: str, font_key: str) -> str:
        s = str(text)
        self.used[font_key].update(s)
        return esc(s)

    def text(
        self,
        x: float,
        y: float,
        content: str,
        font_key: str = "sans500",
        size: float = 16,
        fill: str = TEXT,
        anchor: str = "start",
        extra: str = "",
    ) -> str:
        spec = FONT_SPECS[font_key]
        escaped = self.track(content, font_key)
        fam = f"'{spec['family']}',monospace" if font_key == "mono400" else f"'{spec['family']}',sans-serif"
        return (
            f'<text x="{x:.1f}" y="{y:.1f}" fill="{fill}" '
            f'font-family="{fam}" font-weight="{spec["weight"]}" '
            f'font-size="{size:g}" text-anchor="{anchor}" {extra}>{escaped}</text>'
        )

    def render(self, bg_fill: str = BG, border_color: str = BORDER, radius: int = 18) -> str:
        font_css = FONTS.subset_css(self.used)
        reduced = (
            "@media (prefers-reduced-motion: reduce){"
            "*,*::before,*::after{animation:none !important;transition:none !important;}"
            "}"
        )
        style_block = "\n".join([font_css, *self.css, reduced])
        defs_block = "\n".join(self.defs)
        body_block = "\n".join(self.body)
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" '
            f'xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}" '
            f'role="img" aria-label="{esc(self.title)}">\n'
            f"<title>{esc(self.title)}</title>\n"
            f"<style>\n{style_block}\n</style>\n"
            f"<defs>\n{defs_block}\n</defs>\n"
            f'<rect x="0.75" y="0.75" width="{self.w - 1.5:.2f}" height="{self.h - 1.5:.2f}" '
            f'rx="{radius}" fill="{bg_fill}" stroke="{border_color}" stroke-width="1.5"/>\n'
            f"{body_block}\n"
            f"</svg>\n"
        )


def sample_pill(card: CardBuilder, x: float, y: float, label: str = "") -> str:
    return ""


def icon_svg(icon_id: str, x: float, y: float, size: float, fill: str, opacity: float = 1.0) -> str:
    ic = ICONS.get(icon_id) or ICONS["github"]
    scale = size / 24.0
    op_attr = f' opacity="{opacity:.2f}"' if opacity < 1.0 else ""
    return (
        f'<g transform="translate({x:.1f},{y:.1f}) scale({scale:.4f})"{op_attr}>'
        f'<path d="{ic["path"]}" fill="{fill}"/>'
        f"</g>"
    )


# =============================================================================
# 4. DATA FETCHING (GitHub GraphQL + Achievements Scraper + Avatar + Fallback)
# =============================================================================

GRAPHQL_QUERY = """
query($login: String!) {
  user(login: $login) {
    createdAt
    followers { totalCount }
    repositories(first: 100, ownerAffiliations: OWNER, isFork: false, orderBy: {field: STARGAZERS, direction: DESC}) {
      totalCount
      nodes {
        stargazerCount
        languages(first: 10, orderBy: {field: SIZE, direction: DESC}) {
          edges {
            size
            node { name color }
          }
        }
      }
    }
    repositoriesContributedTo(first: 1, contributionTypes: [COMMIT, PULL_REQUEST, ISSUE]) {
      totalCount
    }
    contributionsCollection {
      totalCommitContributions
      totalPullRequestContributions
      totalIssueContributions
      restrictedContributionsCount
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
            weekday
          }
        }
      }
    }
  }
}
"""


def generate_sample_avatar() -> Image.Image:
    """Offline fallback monogram when avatars.githubusercontent.com cannot be reached."""
    size = 240
    img = Image.new("RGB", (size, size), (13, 17, 23))
    draw = ImageDraw.Draw(img)
    # Subtle warm editorial bands for mosaic tile variety
    draw.ellipse((10, 10, 230, 230), fill=(26, 29, 35))
    draw.pieslice((10, 10, 230, 230), 210, 330, fill=(26, 30, 38))
    draw.pieslice((10, 10, 230, 230), 30, 150, fill=(20, 36, 30))
    draw.ellipse((34, 34, 206, 206), fill=(22, 27, 34))
    # Crisp geometric 'KA' monogram
    # K
    draw.rectangle((66, 76, 82, 164), fill=(201, 209, 217))
    draw.polygon([(82, 118), (114, 76), (132, 76), (96, 120), (134, 164), (114, 164), (82, 124)], fill=(88, 166, 255))
    # A
    draw.polygon([(146, 164), (132, 164), (154, 76), (170, 76), (192, 164), (176, 164), (162, 102)], fill=(201, 209, 217))
    draw.rectangle((146, 132, 178, 145), fill=(63, 185, 80))
    return img


def generate_sample_data() -> dict[str, Any]:
    """Deterministic, clearly labelled sample GitHub dataset."""
    rng = random.Random(20261201)
    today = dt.date.today()
    # Align end to today, build 53 weeks (371 days ending on Saturday of current week)
    days_since_sun = (today.weekday() + 1) % 7
    start_sun = today - dt.timedelta(days=days_since_sun + 52 * 7)
    weeks: list[list[dict[str, Any]]] = []
    all_days: list[dict[str, Any]] = []
    for w in range(53):
        col: list[dict[str, Any]] = []
        wave = 0.55 + 0.45 * math.sin(w * 0.28)
        for d in range(7):
            cur = start_sun + dt.timedelta(days=w * 7 + d)
            if cur > today:
                cnt = 0
            else:
                base = rng.random()
                if base < 0.24:
                    cnt = 0
                elif base < 0.56:
                    cnt = rng.randint(1, 3)
                elif base < 0.80:
                    cnt = rng.randint(4, 7)
                elif base < 0.94:
                    cnt = rng.randint(8, 13)
                else:
                    cnt = rng.randint(14, 21)
                cnt = int(round(cnt * wave))
                # Ensure a realistic active streak ending today
                if (today - cur).days <= 18:
                    cnt = max(cnt, rng.randint(3, 12))
            entry = {"date": cur.isoformat(), "count": cnt, "weekday": d}
            col.append(entry)
            if cur <= today:
                all_days.append(entry)
        weeks.append(col)

    raw_sum = sum(x["count"] for x in all_days) or 1
    target_sum = 476
    scale = target_sum / raw_sum
    for w in weeks:
        for d in w:
            if d["count"] > 0:
                d["count"] = max(1, int(round(d["count"] * scale)))
    # Fine-tune to exact 476
    diff = target_sum - sum(x["count"] for x in all_days)
    nonzero = [x for x in all_days if x["count"] > 1]
    for i in range(abs(diff)):
        if nonzero:
            nonzero[i % len(nonzero)]["count"] += 1 if diff > 0 else -1
    total_contribs = sum(x["count"] for x in all_days)
    return {
        "is_sample": True,
        "commits": 388,
        "prs": 36,
        "issues": 18,
        "stars": 12,
        "followers": 4,
        "repos": 17,
        "contributed_to": 8,
        "years": 2.0,
        "total_contributions": 476,
        "weeks": weeks,
        "days": all_days,
        "languages": [
            {"name": "Python", "bytes": 540000},
            {"name": "TypeScript", "bytes": 360000},
            {"name": "JavaScript", "bytes": 92000},
            {"name": "Shell", "bytes": 42000},
            {"name": "CSS", "bytes": 28000},
            {"name": "HTML", "bytes": 19000},
        ],
        "achievements": [
            {"slug": "pull-shark", "name": "Pull Shark", "tier": "x2", "desc": "Merged PRs"},
            {"slug": "yolo", "name": "YOLO", "tier": "x1", "desc": "Direct Merge"},
            {"slug": "quickdraw", "name": "Quickdraw", "tier": "x1", "desc": "Fast Close"},
        ],
        "avatar": generate_sample_avatar(),
    }


def scrape_achievements(username: str) -> list[dict[str, str]]:
    url = f"https://github.com/{username}?tab=achievements"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        html = resp.read().decode("utf-8", errors="ignore")
    # Match achievement badge slugs and optional x2/x3 tier chips
    found: list[dict[str, str]] = []
    seen: set[str] = set()
    pattern = re.compile(
        r'achievement=([a-z0-9-]+)[^<]{0,400}?(?:class="[^"]*achievement-tier-label[^"]*">\s*(x\d+))?',
        re.IGNORECASE | re.DOTALL,
    )
    labels = {
        "pull-shark": ("Pull Shark", "Merged PRs"),
        "quickdraw": ("Quickdraw", "Fast Close"),
        "yolo": ("YOLO", "Direct Merge"),
        "pair-extraordinaire": ("Pair Extra", "Co-authored"),
        "starstruck": ("Starstruck", "Repo Stars"),
        "galaxy-brain": ("Galaxy Brain", "Accepted Answers"),
        "heart-on-your-sleeve": ("Heart Sleeve", "Community"),
        "public-sponsor": ("Sponsor", "OSS Backing"),
        "arctic-code-vault-contributor": ("Arctic Vault", "2020 Archive"),
    }
    for m in pattern.finditer(html):
        slug = m.group(1).lower()
        if slug in seen:
            continue
        seen.add(slug)
        tier = (m.group(2) or "x1").lower()
        title, desc = labels.get(slug, (slug.replace("-", " ").title(), "GitHub Badge"))
        found.append({"slug": slug, "name": title, "tier": tier, "desc": desc})
        if len(found) >= 6:
            break
    return found


def fetch_github_data() -> dict[str, Any]:
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    username = PROFILE["username"]
    if not token or username in ("", "USERNAME"):
        return generate_sample_data()

    try:
        payload = json.dumps({"query": GRAPHQL_QUERY, "variables": {"login": username}}).encode("utf-8")
        req = urllib.request.Request(
            "https://api.github.com/graphql",
            data=payload,
            headers={
                "Authorization": f"bearer {token}",
                "Content-Type": "application/json",
                "User-Agent": "github-profile-cards/1.0",
            },
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = json.loads(resp.read().decode("utf-8"))
        user = raw["data"]["user"]
        if not user:
            return generate_sample_data()

        cc = user["contributionsCollection"]
        cal = cc["contributionCalendar"]
        weeks: list[list[dict[str, Any]]] = []
        all_days: list[dict[str, Any]] = []
        for w in cal["weeks"][-53:]:
            col = []
            for d in w["contributionDays"]:
                entry = {"date": d["date"], "count": int(d["contributionCount"]), "weekday": int(d["weekday"])}
                col.append(entry)
                all_days.append(entry)
            weeks.append(col)

        stars = sum(int(n["stargazerCount"]) for n in user["repositories"]["nodes"])
        lang_bytes: dict[str, int] = {}
        for repo in user["repositories"]["nodes"]:
            for edge in repo["languages"]["edges"]:
                name = edge["node"]["name"]
                lang_bytes[name] = lang_bytes.get(name, 0) + int(edge["size"])
        languages = [
            {"name": k, "bytes": v}
            for k, v in sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
        ]

        created = dt.datetime.fromisoformat(user["createdAt"].replace("Z", "+00:00"))
        years = max(0.5, (dt.datetime.now(dt.timezone.utc) - created).days / 365.25)

        try:
            achievements = scrape_achievements(username)
        except Exception:
            achievements = []
        if not achievements:
            achievements = generate_sample_data()["achievements"]

        try:
            av_req = urllib.request.Request(
                f"https://avatars.githubusercontent.com/{username}?s=400",
                headers={"User-Agent": "github-profile-cards/1.0"},
            )
            with urllib.request.urlopen(av_req, timeout=10) as resp:
                avatar = Image.open(io.BytesIO(resp.read())).convert("RGB").resize((240, 240))
        except Exception:
            avatar = generate_sample_avatar()

        return {
            "is_sample": False,
            "commits": int(cc["totalCommitContributions"]) + int(cc["restrictedContributionsCount"]),
            "prs": int(cc["totalPullRequestContributions"]),
            "issues": int(cc["totalIssueContributions"]),
            "stars": stars,
            "followers": int(user["followers"]["totalCount"]),
            "repos": int(user["repositories"]["totalCount"]),
            "contributed_to": int(user["repositoriesContributedTo"]["totalCount"]),
            "years": round(years, 1),
            "total_contributions": int(cal["totalContributions"]),
            "weeks": weeks,
            "days": all_days,
            "languages": languages or generate_sample_data()["languages"],
            "achievements": achievements,
            "avatar": avatar,
        }
    except Exception as e:
        print(f"[warn] GitHub fetch failed ({e}); falling back to sample data.", file=sys.stderr)
        return generate_sample_data()


def heat_color(count: int, max_count: int) -> str:
    if count <= 0:
        return HEAT[0]
    ratio = count / max(1, max_count)
    if ratio <= 0.18:
        return HEAT[1]
    if ratio <= 0.38:
        return HEAT[2]
    if ratio <= 0.60:
        return HEAT[3]
    if ratio <= 0.82:
        return HEAT[4]
    return HEAT[5]


def compute_streaks(days: list[dict[str, Any]]) -> dict[str, Any]:
    if not days:
        return {
            "total": 0, "total_range": "—",
            "current": 0, "current_range": "—",
            "longest": 0, "longest_range": "—",
        }
    def fmt_d(iso: str) -> str:
        d = dt.date.fromisoformat(iso)
        return d.strftime("%b %d, %Y")

    total = sum(x["count"] for x in days)
    total_range = f"{fmt_d(days[0]['date'])} – {fmt_d(days[-1]['date'])}"

    longest = 0
    best_s = best_e = days[0]["date"]
    cur = 0
    cur_s = days[0]["date"]
    for item in days:
        if item["count"] > 0:
            if cur == 0:
                cur_s = item["date"]
            cur += 1
            if cur > longest:
                longest = cur
                best_s = cur_s
                best_e = item["date"]
        else:
            cur = 0

    # Current streak ending today or yesterday
    curr_len = 0
    end_idx = len(days) - 1
    if end_idx >= 0 and days[end_idx]["count"] == 0 and end_idx > 0 and days[end_idx - 1]["count"] > 0:
        end_idx -= 1
    c_end = days[end_idx]["date"]
    c_start = c_end
    i = end_idx
    while i >= 0 and days[i]["count"] > 0:
        curr_len += 1
        c_start = days[i]["date"]
        i -= 1

    return {
        "total": total,
        "total_range": total_range,
        "current": curr_len,
        "current_range": f"{fmt_d(c_start)} – {fmt_d(c_end)}" if curr_len else "No active streak",
        "longest": longest,
        "longest_range": f"{fmt_d(best_s)} – {fmt_d(best_e)}" if longest else "—",
    }


def compute_rank(data: dict[str, Any]) -> str:
    score = (
        math.log1p(data["commits"]) * 18
        + math.log1p(data["stars"]) * 14
        + math.log1p(data["prs"]) * 15
        + math.log1p(data["issues"]) * 9
        + math.log1p(data["followers"]) * 10
        + math.log1p(data["repos"]) * 8
    )
    if score >= 340:
        return "S"
    if score >= 285:
        return "A+"
    if score >= 235:
        return "A"
    if score >= 190:
        return "A-"
    if score >= 145:
        return "B+"
    return "B"


def pil_to_b64_png(img: Image.Image, size: int) -> str:
    im = img.resize((size, size), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    im.save(buf, format="PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


# =============================================================================
# 5. CARD 01: HEADER (1280 x 440)
# =============================================================================

def build_header(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 440, f"{PROFILE['name']} — GitHub Profile Header")
    cx, cy = 228, 220
    av_r = 96

    # Avatar PNG + ~450 sampled tiles inside circle
    av_b64 = pil_to_b64_png(data["avatar"], 200)
    grid_n = 24
    av_small = data["avatar"].resize((grid_n, grid_n), Image.Resampling.BILINEAR)
    px = av_small.load()
    tile_sz = (av_r * 2) / grid_n
    rng = random.Random(42)

    card.defs.append(f"""
    <linearGradient id="ringGrad" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="50%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="{SAGE}"/>
    </linearGradient>
    <linearGradient id="scanGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="{BUTTER}" stop-opacity="0.55"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    <clipPath id="avClip"><circle cx="{cx}" cy="{cy}" r="{av_r}"/></clipPath>
    <clipPath id="typeClip0"><rect x="468" y="155" width="760" height="44"/></clipPath>
    """)

    if not STATIC:
        card.css.append(f"""
        @keyframes spinRing {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
        @keyframes tileCycle {{
          0%   {{ transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35); opacity: 0; }}
          16%  {{ transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 1; }}
          28%  {{ transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 1; }}
          34%  {{ transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 0; }}
          78%  {{ transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 0; }}
          84%  {{ transform: translate(0px, 0px) rotate(0deg) scale(1); opacity: 1; }}
          100% {{ transform: translate(var(--dx), var(--dy)) rotate(var(--r)) scale(0.35); opacity: 0; }}
        }}
        @keyframes photoFade {{
          0%, 26%  {{ opacity: 0; }}
          34%, 78% {{ opacity: 1; }}
          86%, 100%{{ opacity: 0; }}
        }}
        @keyframes scanSweep {{
          0%, 34%  {{ transform: translateX(-230px); opacity: 0; }}
          38%      {{ opacity: 0.9; }}
          54%      {{ transform: translateX(230px); opacity: 0.9; }}
          58%, 100%{{ transform: translateX(230px); opacity: 0; }}
        }}
        @keyframes blinkCur {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
        @keyframes pulseDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
        .spin-ring {{ transform-origin: {cx}px {cy}px; animation: spinRing 12s linear infinite; }}
        .av-tile {{ animation: tileCycle 14s cubic-bezier(.22,.8,.36,1) infinite; transform-box: fill-box; transform-origin: center; }}
        .av-photo {{ animation: photoFade 14s ease-in-out infinite; }}
        .av-scan {{ animation: scanSweep 14s ease-in-out infinite; }}
        .cursor {{ animation: blinkCur 0.9s steps(1) infinite; }}
        .status-dot {{ animation: pulseDot 2.2s ease-in-out infinite; }}
        """)
        # Typewriter cycling 4 roles cleanly (16s cycle, 4s per role)
        roles = PROFILE["roles"][:4]
        for idx, role in enumerate(roles):
            tw = FONTS.measure(role, "mono400", 21)
            steps = max(8, len(role))
            s0 = idx * 25
            s_in = s0 + 1
            s_hold1 = s0 + 10
            s_hold2 = s0 + 20
            s_out = s0 + 24
            card.css.append(f"""
            @keyframes role{idx} {{
              0%, {s0}% {{ opacity: 0; }}
              {s_in}%, {s_out}% {{ opacity: 1; }}
              {min(100, s_out + 1)}%, 100% {{ opacity: 0; }}
            }}
            @keyframes roleClip{idx} {{
              0%, {s0}% {{ width: 0px; }}
              {s_hold1}%, {s_hold2}% {{ width: {tw + 4:.1f}px; }}
              {s_out}%, 100% {{ width: 0px; }}
            }}
            @keyframes curMove{idx} {{
              0%, {s0}% {{ transform: translateX(0px); }}
              {s_hold1}%, {s_hold2}% {{ transform: translateX({tw + 6:.1f}px); }}
              {s_out}%, 100% {{ transform: translateX(0px); }}
            }}
            .role-g-{idx} {{ opacity: 0; animation: role{idx} 16s linear infinite; }}
            .role-rect-{idx} {{ animation: roleClip{idx} 16s steps({steps}) infinite; }}
            .cur-g-{idx} {{ animation: curMove{idx} 16s steps({steps}) infinite; }}
            """)

    # Background subtle grid accent on right
    card.body.append(
        '<g opacity="0.22">'
        '<line x1="436" y1="30" x2="436" y2="410" stroke="#26292E" stroke-width="1"/>'
        "</g>"
    )

    # 1) Halo of 52 radial bars (weekly contributions in heat colours)
    week_totals = [sum(d["count"] for d in w) for w in data["weeks"][-52:]]
    max_wk = max(week_totals) if week_totals else 1
    bars_svg = ['<g id="weekly-halo">']
    for i, val in enumerate(week_totals):
        ang = (i / 52.0) * 2 * math.pi - math.pi / 2
        r_in = 123
        bar_len = 8 + (val / max(1, max_wk)) * 28
        r_out = r_in + bar_len
        x1, y1 = cx + r_in * math.cos(ang), cy + r_in * math.sin(ang)
        x2, y2 = cx + r_out * math.cos(ang), cy + r_out * math.sin(ang)
        col = heat_color(val, max_wk)
        bars_svg.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{col}" stroke-width="4.2" stroke-linecap="round"/>'
        )
    bars_svg.append("</g>")
    card.body.append("\n".join(bars_svg))

    # 2) Dashed orbit circle + 8 orbiting tech logos
    orbit_r = 176
    card.body.append(
        f'<circle cx="{cx}" cy="{cy}" r="{orbit_r}" fill="none" '
        f'stroke="#30363D" stroke-width="1.3" stroke-dasharray="5 7"/>'
    )
    orbit_icons = PROFILE["orbit_icons"][:8]
    orb_group = ['<g id="tech-orbit">']
    if not STATIC:
        orb_group.append(
            f'<animateTransform attributeName="transform" type="rotate" '
            f'from="0 {cx} {cy}" to="360 {cx} {cy}" dur="32s" repeatCount="indefinite"/>'
        )
    for idx, ic_id in enumerate(orbit_icons):
        ang = (idx / 8.0) * 2 * math.pi - math.pi / 2
        ox = cx + orbit_r * math.cos(ang)
        oy = cy + orbit_r * math.sin(ang)
        ic = ICONS.get(ic_id, ICONS["python"])
        col = darken_if_light(ic["hex"], 0.72, 0.75)
        inner = []
        if not STATIC:
            inner.append(
                f'<animateTransform attributeName="transform" type="rotate" '
                f'from="0 {ox:.1f} {oy:.1f}" to="-360 {ox:.1f} {oy:.1f}" dur="32s" repeatCount="indefinite"/>'
            )
        inner.append(f'<circle cx="{ox:.1f}" cy="{oy:.1f}" r="16" fill="#161B22" stroke="#30363D" stroke-width="1.3"/>')
        inner.append(icon_svg(ic_id, ox - 9, oy - 9, 18, col))
        orb_group.append(f"<g>{''.join(inner)}</g>")
    orb_group.append("</g>")
    card.body.append("\n".join(orb_group))

    # 3) Spinning tangerine-butter-sage gradient ring
    card.body.append(
        f'<circle class="spin-ring" cx="{cx}" cy="{cy}" r="{av_r + 12}" fill="none" '
        f'stroke="url(#ringGrad)" stroke-width="5.5" stroke-dasharray="180 28 90 22"/>'
    )
    card.body.append(f'<circle cx="{cx}" cy="{cy}" r="{av_r + 3}" fill="#0D1117" stroke="#26292E" stroke-width="1.5"/>')

    # 4) Circular Avatar: ~450 sampled tiles + real photo cross-fade + light scan sweep
    tiles_svg = [f'<g clip-path="url(#avClip)">']
    if not STATIC:
        for gy in range(grid_n):
            for gx in range(grid_n):
                tx = (cx - av_r) + gx * tile_sz
                ty = (cy - av_r) + gy * tile_sz
                mx = tx + tile_sz / 2 - cx
                my = ty + tile_sz / 2 - cy
                if mx * mx + my * my <= (av_r + 2) ** 2:
                    r, g, b = px[gx, gy]
                    ang = math.atan2(my, mx) + rng.uniform(-0.6, 0.6)
                    dist = rng.uniform(55, 130)
                    dx = dist * math.cos(ang)
                    dy = dist * math.sin(ang)
                    rot = rng.randint(-150, 150)
                    delay = rng.uniform(0.0, 0.9)
                    tiles_svg.append(
                        f'<rect class="av-tile" x="{tx:.1f}" y="{ty:.1f}" '
                        f'width="{tile_sz + 0.6:.1f}" height="{tile_sz + 0.6:.1f}" '
                        f'fill="#{r:02X}{g:02X}{b:02X}" '
                        f'style="--dx:{dx:.0f}px;--dy:{dy:.0f}px;--r:{rot}deg;animation-delay:{delay:.2f}s"/>'
                    )
        tiles_svg.append(
            f'<image class="av-photo" x="{cx - av_r}" y="{cy - av_r}" '
            f'width="{av_r * 2}" height="{av_r * 2}" '
            f'href="data:image/png;base64,{av_b64}" preserveAspectRatio="xMidYMid slice"/>'
        )
        tiles_svg.append(
            f'<g class="av-scan"><rect x="{cx - 42}" y="{cy - av_r}" width="84" height="{av_r * 2}" '
            f'fill="url(#scanGrad)" transform="skewX(-18)"/></g>'
        )
    else:
        tiles_svg.append(
            f'<image x="{cx - av_r}" y="{cy - av_r}" width="{av_r * 2}" height="{av_r * 2}" '
            f'href="data:image/png;base64,{av_b64}" preserveAspectRatio="xMidYMid slice"/>'
        )
    tiles_svg.append("</g>")
    card.body.append("\n".join(tiles_svg))

    # 5) Small status bubble at bottom of avatar
    st_text = PROFILE["status"]
    st_w = FONTS.measure(st_text, "mono400", 12) + 34
    st_x = cx - st_w / 2
    st_y = cy + av_r - 6
    card.body.append(
        f'<g transform="translate({st_x:.1f},{st_y:.1f})">'
        f'<rect width="{st_w:.1f}" height="28" rx="14" fill="#161B22" stroke="{BORDER}" stroke-width="1.5"/>'
        f'<circle class="status-dot" cx="15" cy="14" r="4.5" fill="{SAGE}"/>'
        f'{card.text(27, 18.2, st_text, "mono400", 12, TEXT)}'
        f"</g>"
    )

    # 6) Right side: terminal prompt, 70px name, typewriter roles, meta lines, KPI strip
    rx = 468
    if data["is_sample"]:
        card.body.append(sample_pill(card, 1252, 24))

    # "~/github $ whoami"
    p1, p2, p3 = "~/github", "$", "whoami"
    w1 = FONTS.measure(p1, "mono400", 16)
    w2 = FONTS.measure(p2, "mono400", 16)
    card.body.append(card.text(rx, 64, p1, "mono400", 16, SAGE))
    card.body.append(card.text(rx + w1 + 10, 64, p2, "mono400", 16, TANGERINE))
    card.body.append(card.text(rx + w1 + 10 + w2 + 10, 64, p3, "mono400", 16, MUTED))

    # Name in Bricolage 800 at 70px (scaled gently only if > 760px)
    name_sz = 70
    while FONTS.measure(PROFILE["name"], "sans800", name_sz) > 760 and name_sz > 44:
        name_sz -= 2
    card.body.append(card.text(rx, 138, PROFILE["name"], "sans800", name_sz, TEXT))

    # Typewriter cycling 4 roles with tangerine block cursor
    role_y = 182
    card.body.append(card.text(rx, role_y, ">", "mono400", 21, TANGERINE))
    role_x = rx + 22
    if STATIC:
        first_role = PROFILE["roles"][0]
        rw = FONTS.measure(first_role, "mono400", 21)
        card.body.append(card.text(role_x, role_y, first_role, "mono400", 21, BUTTER))
        card.body.append(f'<rect x="{role_x + rw + 6:.1f}" y="{role_y - 17}" width="11" height="21" rx="2" fill="{TANGERINE}"/>')
    else:
        role_cols = ["#3FB950", "#58A6FF", "#79C0FF", "#7EE787"]
        for idx, role in enumerate(PROFILE["roles"][:4]):
            rcol = role_cols[idx % len(role_cols)]
            card.defs.append(
                f'<clipPath id="rc{idx}"><rect class="role-rect-{idx}" x="{role_x}" y="{role_y - 24}" width="0" height="32"/></clipPath>'
            )
            card.body.append(
                f'<g class="role-g-{idx}">'
                f'<g clip-path="url(#rc{idx})">{card.text(role_x, role_y, role, "mono400", 21, rcol)}</g>'
                f'<g class="cur-g-{idx}">'
                f'<rect class="cursor" x="{role_x}" y="{role_y - 17}" width="11" height="21" rx="2" fill="{rcol}"/>'
                f"</g></g>"
            )

    # Location, College, Learning lines with small drawn icons
    meta_rows = [
        ("pin", PROFILE["location"], TANGERINE),
        ("cap", PROFILE["college"], BUTTER),
        ("spark", PROFILE["learning"], SAGE),
    ]
    my = 224
    for kind, label, col in meta_rows:
        if kind == "pin":
            ic = (
                f'<path d="M8 1.5C5.2 1.5 3 3.7 3 6.5c0 3.8 5 8.5 5 8.5s5-4.7 5-8.5c0-2.8-2.2-5-5-5zm0 6.8a1.8 1.8 0 1 1 0-3.6 1.8 1.8 0 0 1 0 3.6z" '
                f'fill="{col}"/>'
            )
        elif kind == "cap":
            ic = (
                f'<path d="M8 2L1 5.5 8 9l7-3.5L8 2zm-4.5 5.2v3.3c0 1.4 2 2.5 4.5 2.5s4.5-1.1 4.5-2.5V7.2L8 9.5 3.5 7.2z" '
                f'fill="{col}"/>'
            )
        else:
            ic = (
                f'<path d="M8 1l1.8 4.6L14.5 7l-4.7 1.4L8 13l-1.8-4.6L1.5 7l4.7-1.4L8 1z" fill="{col}"/>'
            )
        card.body.append(f'<g transform="translate({rx},{my - 13})">{ic}</g>')
        card.body.append(card.text(rx + 26, my, label, "sans500", 15.5, MUTED))
        my += 30

    # Bottom KPI strip: Followers, Stars, Repos, Yearly Contributions
    kpis = [
        ("Followers", fmt_num(data["followers"]), TANGERINE),
        ("Stars", fmt_num(data["stars"]), BUTTER),
        ("Repos", fmt_num(data["repos"]), SAGE),
        ("Yearly contribs", fmt_num(data["total_contributions"]), BLUSH),
    ]
    kx = rx
    ky = 334
    box_w = 180
    gap = 14
    for k_idx, (label, val, _col) in enumerate(kpis):
        is_lead = (k_idx == 3)
        val_col = SAGE if is_lead else TEXT
        b_col = "#30363D" if is_lead else BORDER
        card.body.append(
            f'<g transform="translate({kx},{ky})">'
            f'<rect width="{box_w}" height="74" rx="12" fill="{SURFACE}" stroke="{b_col}" stroke-width="1.2"/>'
            f'{card.text(18, 36, val, "sans700", 24, val_col)}'
            f'{card.text(18, 57, label, "mono400", 11, MUTED)}'
            f"</g>"
        )
        kx += box_w + gap

    return card.render()


# =============================================================================
# 6. CARD 02: ABOUT AS A CHAT APP (1280 x 560)
# =============================================================================

def build_about(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 560, "About Me — Chat")
    av_b64 = pil_to_b64_png(data["avatar"], 80)

    card.defs.append('<clipPath id="miniAv"><circle cx="48" cy="35" r="19"/></clipPath>')

    # Header bar
    card.body.append(
        f'<path d="M18 1.5 H1262 A16.5 16.5 0 0 1 1278.5 18 V68 H1.5 V18 A16.5 16.5 0 0 1 18 1.5 Z" '
        f'fill="{SURFACE}" stroke="{BORDER}" stroke-width="1"/>'
    )
    card.body.append(
        f'<image x="29" y="16" width="38" height="38" clip-path="url(#miniAv)" '
        f'href="data:image/png;base64,{av_b64}"/>'
    )
    card.body.append(f'<circle cx="62" cy="49" r="5.5" fill="{SAGE}" stroke="{SURFACE}" stroke-width="2"/>')
    card.body.append(card.text(80, 32, f"About · {PROFILE['name']}", "sans800", 17, TEXT))
    card.body.append(card.text(80, 52, "online · usually replies in a commit", "mono400", 12.5, SAGE))
    card.body.append(card.text(1248, 41, "VIPS-TC · B.Tech AI & ML", "mono400", 12, BUTTER, "end"))

    # Flatten 8 alternating messages
    msgs: list[tuple[str, str]] = []
    for q, a in PROFILE["chat_qa"][:4]:
        msgs.append(("left", q))
        msgs.append(("right", a))

    if not STATIC:
        card.css.append("""
        @keyframes dotBounce {
          0%, 80%, 100% { transform: translateY(0px); opacity: 0.4; }
          40% { transform: translateY(-4px); opacity: 1; }
        }
        .td1 { animation: dotBounce 0.9s ease-in-out infinite; }
        .td2 { animation: dotBounce 0.9s ease-in-out 0.15s infinite; }
        .td3 { animation: dotBounce 0.9s ease-in-out 0.30s infinite; }
        """)

    # Render 8 alternating bubbles with typing indicator on 22s loop
    y = 88
    step_h = 56
    for idx, (side, msg) in enumerate(msgs):
        # Measure exact bubble width via hmtx
        font_key = "sans500"
        fsize = 14.5
        max_tw = 760
        lines = FONTS.wrap(msg, font_key, fsize, max_tw, max_lines=1)
        line = lines[0]
        tw = FONTS.measure(line, font_key, fsize)
        bw = min(820, max(160, tw + 36))
        bh = 42
        bx = 34 if side == "left" else (1246 - bw)
        fill = "#161B22" if side == "left" else "#C9D1D9"
        tfill = "#C9D1D9" if side == "left" else "#0D1117"
        stroke = "#30363D" if side == "left" else "none"

        # Fast, readable 22s loop: bubbles appear in the first 8s and stay visible through 96%
        t_type_start = idx * 4.2
        t_msg_show = t_type_start + 2.4
        t_reset = 95.0

        if not STATIC:
            if idx == 0:
                card.css.append(f"""
                @keyframes msg0 {{
                  0%, {t_reset:.1f}% {{ opacity: 1; transform: translateY(0px); }}
                  97.5%, 100% {{ opacity: 0; transform: translateY(-4px); }}
                }}
                .msg-0 {{ opacity: 1; animation: msg0 22s ease-out infinite; }}
                """)
            else:
                card.css.append(f"""
                @keyframes typ{idx} {{
                  0%, {max(0.0, t_type_start - 0.4):.1f}% {{ opacity: 0; }}
                  {t_type_start:.1f}%, {t_msg_show - 0.3:.1f}% {{ opacity: 1; }}
                  {t_msg_show:.1f}%, 100% {{ opacity: 0; }}
                }}
                @keyframes msg{idx} {{
                  0%, {t_msg_show - 0.3:.1f}% {{ opacity: 0; transform: translateY(6px); }}
                  {t_msg_show + 1.4:.1f}%, {t_reset:.1f}% {{ opacity: 1; transform: translateY(0px); }}
                  97.5%, 100% {{ opacity: 0; transform: translateY(-4px); }}
                }}
                .typ-{idx} {{ opacity: 0; animation: typ{idx} 22s linear infinite; }}
                .msg-{idx} {{ opacity: 0; animation: msg{idx} 22s ease-out infinite; }}
                """)
            if idx > 0:
                tx = 34 if side == "left" else (1246 - 68)
                dot_col = MUTED if side == "left" else "#0F1012"
                card.body.append(
                    f'<g transform="translate({tx:.1f},{y:.1f})">'
                    f'<g class="typ-{idx}">'
                    f'<rect width="68" height="36" rx="18" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
                    f'<circle class="td1" cx="22" cy="18" r="3.5" fill="{dot_col}"/>'
                    f'<circle class="td2" cx="34" cy="18" r="3.5" fill="{dot_col}"/>'
                    f'<circle class="td3" cx="46" cy="18" r="3.5" fill="{dot_col}"/>'
                    f"</g></g>"
                )

        inner_open = f'<g class="msg-{idx}">' if not STATIC else "<g>"
        card.body.append(
            f'<g transform="translate({bx:.1f},{y:.1f})">{inner_open}'
            f'<rect width="{bw:.1f}" height="{bh}" rx="16" fill="{fill}" stroke="{stroke}" stroke-width="1"/>'
            f'{card.text(18, 26, line, font_key, fsize, tfill)}'
            f"</g></g>"
        )
        y += step_h

    return card.render()


# =============================================================================
# 7. CARD 03: TECH STACK — 36 TOOLS ON 3 TILTED 3D RINGS (1280 x 520)
# =============================================================================

def build_tech_stack() -> str:
    card = CardBuilder(1280, 456, "Tech Stack — 3D Rings")

    card.defs.append("""
    <radialGradient id="creamBall" cx="34%" cy="30%" r="70%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="55%" stop-color="#F1EAE0"/>
      <stop offset="88%" stop-color="#CFC6B8"/>
      <stop offset="100%" stop-color="#B7AD9E"/>
    </radialGradient>
    <radialGradient id="ballSpec" cx="32%" cy="26%" r="36%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.95"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </radialGradient>
    <filter id="ballShadow" x="-30%" y="-30%" width="160%" height="160%">
      <feDropShadow dx="0" dy="6" stdDeviation="4.5" flood-color="#000000" flood-opacity="0.55"/>
    </filter>
    """)

    # Header
    card.body.append(card.text(36, 44, "Tech stack", "sans800", 24, TEXT))

    centers = [(228, 272, -11), (640, 272, 10), (1052, 272, -11)]
    rx, ry = 166, 70
    steps = 24

    for r_idx, ring in enumerate(PROFILE["tech_rings"]):
        cx, cy, tilt = centers[r_idx]
        col = ring["color"]
        direction = ring["dir"]
        dur = ring["dur"]
        tools = ring["tools"][:12]

        # Ring title in small coloured mono text above each ring
        card.body.append(card.text(cx, 114, ring["title"], "mono400", 13, col, "middle"))

        # Back half of tilted track + center hub
        rad_tilt = math.radians(tilt)
        ct, st = math.cos(rad_tilt), math.sin(rad_tilt)

        def orbit_pt(theta: float) -> tuple[float, float, float]:
            lx = rx * math.cos(theta)
            ly = ry * math.sin(theta)
            # Rotate by tilt
            x = cx + lx * ct - ly * st
            y = cy + lx * st + ly * ct
            # depth z in [-1 (back), +1 (front)]
            z = math.sin(theta)
            return x, y, z

        # Draw back arc (theta in [pi, 2*pi])
        back_pts = [orbit_pt(math.pi + (k / 24.0) * math.pi) for k in range(25)]
        front_pts = [orbit_pt((k / 24.0) * math.pi) for k in range(25)]
        back_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in back_pts)
        front_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in front_pts)

        card.body.append(
            f'<path d="{back_d}" fill="none" stroke="{col}" stroke-width="1.6" stroke-opacity="0.22" stroke-dasharray="4 6"/>'
        )

        # Back layer clip & front layer clip (split along tilted axis)
        # In STATIC mode we sort by z-depth; in animated mode we render each ball
        # with SMIL translate + scale + opacity so front items grow & brighten
        # and clip back vs front halves cleanly around the central hub!
        back_layer: list[str] = []
        front_layer: list[str] = []

        for t_idx, tool_id in enumerate(tools):
            ic = ICONS.get(tool_id, ICONS["python"])
            brand_col = darken_if_light(ic["hex"])
            theta0 = (t_idx / len(tools)) * 2 * math.pi

            # Precompute SMIL keyframe tables
            trans_vals = []
            scale_vals = []
            op_vals = []
            for k in range(steps + 1):
                th = theta0 + direction * (k / steps) * 2 * math.pi
                px, py, pz = orbit_pt(th)
                sc = 0.68 + 0.42 * ((pz + 1.0) / 2.0)  # 0.68 back -> 1.10 front
                op = 0.42 + 0.58 * ((pz + 1.0) / 2.0)  # 0.42 back -> 1.00 front
                trans_vals.append(f"{px:.1f} {py:.1f}")
                scale_vals.append(f"{sc:.3f}")
                op_vals.append(f"{op:.2f}")

            x0, y0, z0 = orbit_pt(theta0)
            sc0 = 0.68 + 0.42 * ((z0 + 1.0) / 2.0)
            op0 = 0.42 + 0.58 * ((z0 + 1.0) / 2.0)

            lbl_txt = ic["title"]
            lbl_w = FONTS.measure(lbl_txt, "mono400", 10.5) + 12
            ball_core = (
                f'<circle cx="0" cy="0" r="22" fill="url(#creamBall)" stroke="#9C9283" stroke-width="1.1" filter="url(#ballShadow)"/>'
                f'<ellipse cx="-7" cy="-9" rx="9" ry="5.5" fill="url(#ballSpec)" transform="rotate(-24 -7 -9)"/>'
                f'{icon_svg(tool_id, -11.5, -11.5, 23, brand_col)}'
                f'<rect x="{-lbl_w / 2:.1f}" y="25" width="{lbl_w:.1f}" height="17" rx="8.5" fill="#0D1117" fill-opacity="0.92" stroke="{col}" stroke-opacity="0.55" stroke-width="0.9"/>'
                f'{card.text(0, 36.8, lbl_txt, "mono400", 10.5, col, "middle")}'
            )

            if STATIC:
                node = (
                    f'<g transform="translate({x0:.1f},{y0:.1f}) scale({sc0:.3f})" opacity="{op0:.2f}">'
                    f"{ball_core}</g>"
                )
                (back_layer if z0 < 0 else front_layer).append(node)
            else:
                # Split into back-half opacity (visible when z < 0) and front-half opacity (visible when z >= 0)
                back_ops = []
                front_ops = []
                for k in range(steps + 1):
                    th = theta0 + direction * (k / steps) * 2 * math.pi
                    pz = math.sin(th)
                    op = 0.42 + 0.58 * ((pz + 1.0) / 2.0)
                    back_ops.append(f"{op:.2f}" if pz < 0 else "0")
                    front_ops.append(f"{op:.2f}" if pz >= 0 else "0")

                t_str = ";".join(trans_vals)
                s_str = ";".join(scale_vals)
                back_layer.append(
                    f'<g><animateTransform attributeName="transform" type="translate" values="{t_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{s_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(back_ops)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f"{ball_core}</g></g>"
                )
                front_layer.append(
                    f'<g><animateTransform attributeName="transform" type="translate" values="{t_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<g><animateTransform attributeName="transform" type="scale" values="{s_str}" dur="{dur}s" repeatCount="indefinite"/>'
                    f'<animate attributeName="opacity" values="{";".join(front_ops)}" dur="{dur}s" repeatCount="indefinite"/>'
                    f"{ball_core}</g></g>"
                )

        card.body.append("\n".join(back_layer))

        # Center 3D disc/hub between back and front halves
        card.body.append(
            f'<g transform="translate({cx},{cy}) rotate({tilt})">'
            f'<ellipse cx="0" cy="0" rx="52" ry="22" fill="#161B22" stroke="{col}" stroke-width="1.6" stroke-opacity="0.65"/>'
            f'<ellipse cx="0" cy="0" rx="34" ry="13" fill="{col}" fill-opacity="0.14"/>'
            f"</g>"
        )
        card.body.append(
            f'<path d="{front_d}" fill="none" stroke="{col}" stroke-width="2" stroke-opacity="0.55"/>'
        )
        card.body.append("\n".join(front_layer))


    return card.render()


# =============================================================================
# 8. CARD 04a: GITHUB STATS — ISOMETRIC 3D BARS + GOLD RANK COIN (630 x 410)
# =============================================================================

def build_github_stats(data: dict[str, Any]) -> str:
    card = CardBuilder(630, 410, "GitHub Stats — 3D Isometric Bars & Rank Coin")
    rank = compute_rank(data)

    card.defs.append(f"""
    <linearGradient id="goldCoin" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFF2B2"/>
      <stop offset="35%" stop-color="{BUTTER}"/>
      <stop offset="70%" stop-color="#D49A2A"/>
      <stop offset="100%" stop-color="#8A5E14"/>
    </linearGradient>
    <linearGradient id="goldInner" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#C98D22"/>
      <stop offset="100%" stop-color="#FFE285"/>
    </linearGradient>
    """)

    if not STATIC:
        card.css.append("""
        @keyframes coinFlip {
          0%, 72%, 100% { transform: scaleX(1); }
          84% { transform: scaleX(0.08); }
        }
        @keyframes barGrow {
          0% { transform: scaleY(0.04); opacity: 0.2; }
          100% { transform: scaleY(1); opacity: 1; }
        }
        @keyframes valPop {
          0%, 60% { opacity: 0; transform: translateY(6px); }
          100% { opacity: 1; transform: translateY(0px); }
        }
        .coin-spin { transform-origin: 536px 218px; animation: coinFlip 6s ease-in-out infinite; }
        """)

    card.body.append(card.text(28, 42, "GitHub stats", "sans800", 22, TEXT))
    card.body.append(card.text(28, 63, "Log-scaled isometric activity", "mono400", 11.5, MUTED))
    if data["is_sample"]:
        card.body.append(sample_pill(card, 606, 22))

    # Isometric floor platform
    card.body.append(
        '<polygon points="24,330 438,330 462,310 48,310" fill="#161B22" stroke="#26292E" stroke-width="1.2"/>'
    )

    metrics = [
        ("Commits", data["commits"], TANGERINE, "#B1BAC4", "#8B949E"),
        ("Stars", data["stars"], BUTTER, "#9EA4B0", "#6F7582"),
        ("PRs", data["prs"], SAGE, "#2EA043", "#238636"),
        ("Issues", data["issues"], BLUSH, "#747B8A", "#505663"),
        ("Repos", data["repos"], TANGERINE, "#B1BAC4", "#8B949E"),
        ("Contrib", data["contributed_to"], BUTTER, "#9EA4B0", "#6F7582"),
    ]
    max_log = max(math.log1p(m[1]) for m in metrics) or 1.0
    base_y = 324
    start_x = 52
    step_x = 64
    bw = 26
    dx = 12
    dy = 8

    for idx, (label, val, c_top, c_left, c_right) in enumerate(metrics):
        h = 28 + (math.log1p(val) / max_log) * 165
        x = start_x + idx * step_x
        top_y = base_y - h
        # Isometric bar: front-left face, front-right face, top diamond
        bar_svg = (
            f'<polygon points="{x},{base_y} {x + bw},{base_y} {x + bw},{top_y:.1f} {x},{top_y:.1f}" fill="{c_left}"/>'
            f'<polygon points="{x + bw},{base_y} {x + bw + dx},{base_y - dy} {x + bw + dx},{top_y - dy:.1f} {x + bw},{top_y:.1f}" fill="{c_right}"/>'
            f'<polygon points="{x},{top_y:.1f} {x + bw},{top_y:.1f} {x + bw + dx},{top_y - dy:.1f} {x + dx},{top_y - dy:.1f}" fill="{c_top}"/>'
        )
        if not STATIC:
            delay = idx * 0.12
            card.body.append(
                f'<g style="transform-origin:{x}px {base_y}px;animation:barGrow 0.9s cubic-bezier(.22,.8,.36,1) {delay:.2f}s both">{bar_svg}</g>'
            )
            card.body.append(
                f'<g style="animation:valPop 1.1s ease-out {delay:.2f}s both">'
                f'{card.text(x + bw / 2 + 4, top_y - 16, fmt_num(val), "mono400", 11.5, TEXT, "middle")}'
                f"</g>"
            )
        else:
            card.body.append(bar_svg)
            card.body.append(card.text(x + bw / 2 + 4, top_y - 16, fmt_num(val), "mono400", 11.5, TEXT, "middle"))

        card.body.append(card.text(x + bw / 2 + 2, base_y + 22, label, "mono400", 11, MUTED, "middle"))

    # Gold 3D Rank Coin on the right
    coin_cx, coin_cy = 536, 218
    card.body.append(f'<ellipse cx="{coin_cx}" cy="{coin_cy + 74}" rx="42" ry="9" fill="#000000" opacity="0.45"/>')
    coin_g = (
        f'<g class="coin-spin">'
        f'<circle cx="{coin_cx + 5}" cy="{coin_cy}" r="56" fill="#78500E"/>'
        f'<circle cx="{coin_cx}" cy="{coin_cy}" r="56" fill="url(#goldCoin)" stroke="#FFF5C8" stroke-width="2"/>'
        f'<circle cx="{coin_cx}" cy="{coin_cy}" r="45" fill="url(#goldInner)" stroke="#7A5210" stroke-width="1.5" stroke-dasharray="4 3"/>'
        f'{card.text(coin_cx, coin_cy + 16, rank, "sans800", 44, "#2B1B04", "middle")}'
        f"</g>"
    )
    card.body.append(coin_g)
    card.body.append(card.text(coin_cx, coin_cy + 102, "Profile rank", "mono400", 11, BUTTER, "middle"))
    card.body.append(card.text(coin_cx, coin_cy + 120, f"{data['years']}y active", "mono400", 10.5, MUTED, "middle"))

    return card.render()


# =============================================================================
# 9. CARD 04b: MOST USED LANGUAGES — 3D TILTED DONUT (630 x 410)
# =============================================================================

def _hex_darken(hex_col: str, factor: float = 0.62) -> str:
    h = hex_col.lstrip("#")
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"#{int(r*factor):02X}{int(g*factor):02X}{int(b*factor):02X}"


def build_languages(data: dict[str, Any]) -> str:
    card = CardBuilder(630, 410, "Most Used Languages — 3D Tilted Donut")

    if not STATIC:
        card.css.append("""
        @keyframes sliceDrop {
          0% { transform: translateY(-28px); opacity: 0; }
          100% { transform: translateY(0px); opacity: 1; }
        }
        @keyframes topLift {
          0%, 35%, 100% { transform: translateY(0px); }
          55%, 75% { transform: translateY(-12px); }
        }
        .top-lift { animation: topLift 6s ease-in-out infinite; }
        """)

    card.body.append(card.text(28, 42, "Most used languages", "sans800", 22, TEXT))
    card.body.append(card.text(28, 63, "By repository byte share", "mono400", 11.5, MUTED))
    if data["is_sample"]:
        card.body.append(sample_pill(card, 606, 22))

    langs = data["languages"][:6]
    total_b = sum(l["bytes"] for l in langs) or 1
    cx, cy = 195, 226
    rx_o, ry_o = 128, 74
    rx_i, ry_i = 60, 34
    depth = 26

    # Shadow ellipse beneath donut
    card.body.append(f'<ellipse cx="{cx}" cy="{cy + depth + 16}" rx="{rx_o + 4}" ry="{ry_o - 2}" fill="#000000" opacity="0.38"/>')

    # Compute angular slices starting from front-right (0.15*pi)
    slices = []
    ang = -math.pi * 0.65
    for idx, item in enumerate(langs):
        frac = item["bytes"] / total_b
        sweep = frac * 2 * math.pi
        slices.append((idx, item["name"], frac, ang, ang + sweep, LANG_PALETTE[idx % len(LANG_PALETTE)]))
        ang += sweep

    def arc_pts(a0: float, a1: float, rx: float, ry: float, y_off: float = 0.0, n: int = 28) -> list[tuple[float, float]]:
        return [
            (cx + rx * math.cos(a0 + (a1 - a0) * k / n), cy + y_off + ry * math.sin(a0 + (a1 - a0) * k / n))
            for k in range(n + 1)
        ]

    # Sort back slices first so front extruded walls draw cleanly on top
    ordered = sorted(slices, key=lambda s: math.sin((s[3] + s[4]) / 2.0))

    for idx, name, frac, a0, a1, col in ordered:
        dark = _hex_darken(col, 0.58)
        outer_top = arc_pts(a0, a1, rx_o, ry_o, 0)
        inner_top = arc_pts(a1, a0, rx_i, ry_i, 0)
        top_d = "M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in outer_top + inner_top) + " Z"

        # Extruded outer wall (only front-facing sub-segments where sin(a) > 0)
        wall_paths = []
        n_seg = 28
        for k in range(n_seg):
            ta = a0 + (a1 - a0) * k / n_seg
            tb = a0 + (a1 - a0) * (k + 1) / n_seg
            if math.sin((ta + tb) / 2.0) >= -0.05:
                x1, y1 = cx + rx_o * math.cos(ta), cy + ry_o * math.sin(ta)
                x2, y2 = cx + rx_o * math.cos(tb), cy + ry_o * math.sin(tb)
                wall_paths.append(
                    f'<polygon points="{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x2:.1f},{y2 + depth:.1f} {x1:.1f},{y1 + depth:.1f}" fill="{dark}"/>'
                )
        # Inner back wall visible when sin(a) < 0
        for k in range(n_seg):
            ta = a0 + (a1 - a0) * k / n_seg
            tb = a0 + (a1 - a0) * (k + 1) / n_seg
            if math.sin((ta + tb) / 2.0) <= 0.05:
                x1, y1 = cx + rx_i * math.cos(ta), cy + ry_i * math.sin(ta)
                x2, y2 = cx + rx_i * math.cos(tb), cy + ry_i * math.sin(tb)
                wall_paths.append(
                    f'<polygon points="{x1:.1f},{y1:.1f} {x2:.1f},{y2:.1f} {x2:.1f},{y2 + depth:.1f} {x1:.1f},{y1 + depth:.1f}" fill="{_hex_darken(col, 0.42)}"/>'
                )

        slice_svg = "".join(wall_paths) + f'<path d="{top_d}" fill="{col}" stroke="{BG}" stroke-width="1.2"/>'
        if not STATIC:
            delay = idx * 0.10
            if idx == 0:
                card.body.append(
                    f'<g style="animation:sliceDrop 0.8s ease-out {delay:.2f}s both">'
                    f'<g class="top-lift">{slice_svg}</g></g>'
                )
            else:
                card.body.append(f'<g style="animation:sliceDrop 0.8s ease-out {delay:.2f}s both">{slice_svg}</g>')
        else:
            card.body.append(slice_svg)

    # Center percentage readout for top language
    top_l = langs[0]
    top_pct = (top_l["bytes"] / total_b) * 100
    card.body.append(card.text(cx, cy + 4, f"{top_pct:.0f}%", "sans800", 22, TEXT, "middle"))
    card.body.append(card.text(cx, cy + 20, top_l["name"], "mono400", 10.5, BUTTER, "middle"))

    # Right-side Percentage Legend
    lx = 368
    ly = 122
    for idx, item in enumerate(langs):
        pct = (item["bytes"] / total_b) * 100
        col = LANG_PALETTE[idx % len(LANG_PALETTE)]
        card.body.append(
            f'<g transform="translate({lx},{ly})">'
            f'<rect width="12" height="12" rx="3" y="2" fill="{col}"/>'
            f'{card.text(22, 13, item["name"], "sans700", 14, TEXT)}'
            f'{card.text(230, 13, f"{pct:.1f}%", "mono400", 13.5, MUTED, "end")}'
            f'<rect x="22" y="21" width="208" height="4" rx="2" fill="#161B22"/>'
            f'<rect x="22" y="21" width="{max(4, 2.08 * pct):.1f}" height="4" rx="2" fill="{col}"/>'
            f"</g>"
        )
        ly += 44

    return card.render()


# =============================================================================
# 10. CARD 05: STREAK CARD (1280 x 240)
# =============================================================================

def build_streak(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 240, "GitHub Contribution Streak")
    st = compute_streaks(data["days"])
    prog = min(1.0, st["current"] / max(1, st["longest"]))
    circ = 2 * math.pi * 66
    dash_off = circ * (1.0 - max(0.08, prog))

    card.defs.append(f"""
    <linearGradient id="flameGrad" x1="0%" y1="100%" x2="0%" y2="0%">
      <stop offset="0%" stop-color="{TANGERINE}"/>
      <stop offset="65%" stop-color="{BUTTER}"/>
      <stop offset="100%" stop-color="#FFF5C8"/>
    </linearGradient>
    """)

    if not STATIC:
        card.css.append(f"""
        @keyframes flicker {{
          0%, 100% {{ transform: scale(1) rotate(-2deg); }}
          50% {{ transform: scale(1.12) rotate(3deg); }}
        }}
        @keyframes ringFill {{
          from {{ stroke-dashoffset: {circ:.1f}; }}
          to {{ stroke-dashoffset: {dash_off:.1f}; }}
        }}
        .flame {{ transform-origin: 13px 16px; animation: flicker 1.6s ease-in-out infinite; }}
        .streak-ring {{ animation: ringFill 1.8s cubic-bezier(.22,.8,.36,1) forwards; }}
        """)

    if data["is_sample"]:
        card.body.append(sample_pill(card, 1252, 18))

    # Dividers
    card.body.append(f'<line x1="426" y1="36" x2="426" y2="204" stroke="{BORDER}" stroke-width="1.5"/>')
    card.body.append(f'<line x1="854" y1="36" x2="854" y2="204" stroke="{BORDER}" stroke-width="1.5"/>')

    # Left: Total Contributions
    card.body.append(card.text(213, 108, fmt_num(st["total"]), "sans800", 52, TEXT, "middle"))
    card.body.append(card.text(213, 146, "Total contributions", "mono400", 13, TANGERINE, "middle"))
    card.body.append(card.text(213, 174, st["total_range"], "mono400", 12, MUTED, "middle"))

    # Center: Current Streak with animated flame + progress ring
    cx, cy = 640, 114
    card.body.append(f'<circle cx="{cx}" cy="{cy}" r="66" fill="none" stroke="#161B22" stroke-width="7"/>')
    card.body.append(
        f'<circle class="streak-ring" cx="{cx}" cy="{cy}" r="66" fill="none" stroke="{TANGERINE}" '
        f'stroke-width="7" stroke-linecap="round" stroke-dasharray="{circ:.1f}" '
        f'stroke-dashoffset="{dash_off:.1f}" transform="rotate(-90 {cx} {cy})"/>'
    )
    # Flame badge cutting top of ring
    card.body.append(f'<circle cx="{cx}" cy="{cy - 66}" r="18" fill="{BG}"/>')
    card.body.append(
        f'<g transform="translate({cx - 13},{cy - 84})"><g class="flame">'
        f'<path d="M13 2c1.2 4.5 6 7 6 12.5a7 7 0 1 1-14 0c0-3.2 1.8-5.8 3.2-7.5.3 2.1 1.6 3.2 2.4 3.4C9.8 7.5 11.2 4.6 13 2z" fill="url(#flameGrad)"/>'
        f'<path d="M13 10.5c1.5 2 3 3.6 3 5.5a3 3 0 1 1-6 0c0-1.6 1.2-3.4 3-5.5z" fill="#FFF8DC"/>'
        f"</g></g>"
    )
    card.body.append(card.text(cx, cy + 16, str(st["current"]), "sans800", 48, BUTTER, "middle"))
    card.body.append(card.text(cx, 202, "Current streak", "mono400", 13, BUTTER, "middle"))
    card.body.append(card.text(cx, 222, st["current_range"], "mono400", 11.5, MUTED, "middle"))

    # Right: Longest Streak
    card.body.append(card.text(1067, 108, str(st["longest"]), "sans800", 52, SAGE, "middle"))
    card.body.append(card.text(1067, 146, "Longest streak", "mono400", 13, SAGE, "middle"))
    card.body.append(card.text(1067, 174, st["longest_range"], "mono400", 12, MUTED, "middle"))

    return card.render()


# =============================================================================
# 11. CARD 06: CONTRIBUTION TETRIS (1280 x 360)
# =============================================================================

def build_contribution_tetris(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 360, "Contribution Tetris — 53x7 Animated Grid")
    weeks = data["weeks"][-53:]
    all_cnts = [d["count"] for w in weeks for d in w]
    max_c = max(all_cnts) if all_cnts else 1

    # Grid geometry
    gx0, gy0 = 76, 140
    cell, gap = 18, 4
    pitch = cell + gap  # 22px * 53 = 1166px -> right edge 1242px

    # Find busiest day & today
    busiest = (0, 0, 0, "")
    today_pos = (len(weeks) - 1, 0)
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w):
            if d["count"] > busiest[2]:
                busiest = (wi, di, d["count"], d["date"])
            if d["count"] > 0:
                today_pos = (wi, di)

    # Mask for light sweep across grid squares
    mask_rects = []
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w):
            x = gx0 + wi * pitch
            y = gy0 + di * pitch
            mask_rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="#FFFFFF"/>')

    card.defs.append(f"""
    <mask id="gridMask">{''.join(mask_rects)}</mask>
    <linearGradient id="tetrisSweep" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0"/>
      <stop offset="50%" stop-color="#FFFFFF" stop-opacity="0.34"/>
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0"/>
    </linearGradient>
    """)

    if not STATIC:
        card.css.append("""
        @keyframes tetrisDrop {
          0%, var(--t0)   { transform: translateY(-96px) scale(0.92); opacity: 0; }
          var(--t1)       { transform: translateY(3px) scale(1.03); opacity: 1; }
          var(--t2)       { transform: translateY(0px) scale(1); opacity: 1; }
          84%             { transform: translateY(0px) scale(1); opacity: 1; }
          92%             { transform: translateY(0px) scale(1.22); opacity: 0.9; }
          98%, 100%       { transform: translateY(0px) scale(0.1); opacity: 0; }
        }
        @keyframes craneRide {
          0%   { transform: translateX(0px); }
          56%  { transform: translateX(1144px); }
          84%  { transform: translateX(1144px); }
          98%, 100% { transform: translateX(0px); }
        }
        @keyframes sweepPass {
          0%, 58%  { transform: translateX(-220px); }
          82%      { transform: translateX(1320px); }
          100%     { transform: translateX(1320px); }
        }
        @keyframes todayPulse {
          0%, 100% { stroke-opacity: 1; stroke-width: 2.2; }
          50%      { stroke-opacity: 0.35; stroke-width: 3.4; }
        }
        .crane-trolley { animation: craneRide 16s linear infinite; }
        .grid-sweep { animation: sweepPass 16s ease-in-out infinite; }
        .today-cell { animation: todayPulse 1.8s ease-in-out infinite; }
        """)
        # Note: CSS custom properties inside @keyframes selectors aren't supported in browsers;
        # use clean per-column animation-delay instead with a universal keyframe!
        card.css[-1] = """
        @keyframes colDrop {
          0%   { transform: translateY(-76px) scale(0.92); opacity: 0; }
          7%   { transform: translateY(3px) scale(1.02); opacity: 1; }
          11%  { transform: translateY(0px) scale(1); opacity: 1; }
          82%  { transform: translateY(0px) scale(1); opacity: 1; }
          90%  { transform: translateY(0px) scale(1.18); opacity: 0.85; }
          96%, 100% { transform: translateY(0px) scale(0.05); opacity: 0; }
        }
        @keyframes craneRide {
          0%   { transform: translateX(0px); }
          56%  { transform: translateX(1144px); }
          84%  { transform: translateX(1144px); }
          98%, 100% { transform: translateX(0px); }
        }
        @keyframes sweepPass {
          0%, 58%  { transform: translateX(-220px); }
          82%      { transform: translateX(1320px); }
          100%     { transform: translateX(1320px); }
        }
        @keyframes todayPulse {
          0%, 100% { stroke-opacity: 1; }
          50%      { stroke-opacity: 0.25; }
        }
        .t-col { animation: colDrop 16s cubic-bezier(.22,.85,.36,1) infinite; transform-box: fill-box; transform-origin: center; }
        .crane-trolley { animation: craneRide 16s linear infinite; }
        .grid-sweep { animation: sweepPass 16s ease-in-out infinite; }
        .today-cell { animation: todayPulse 1.8s ease-in-out infinite; }
        """

    # Header
    card.body.append(card.text(36, 44, "Contribution Tetris", "sans800", 24, TEXT))
    card.body.append(card.text(36, 65, f"{fmt_num(data['total_contributions'])} contributions across 53 weeks", "mono400", 12, MUTED))

    # Less-to-More legend (top right)
    leg_x = 1044
    if data["is_sample"]:
        card.body.append(sample_pill(card, leg_x - 18, 26))
    card.body.append(card.text(leg_x, 42, "Less", "mono400", 11, MUTED))
    for i, c in enumerate(HEAT):
        card.body.append(f'<rect x="{leg_x + 36 + i * 18}" y="31" width="13" height="13" rx="3" fill="{c}"/>')
    card.body.append(card.text(leg_x + 36 + len(HEAT) * 18 + 6, 42, "More", "mono400", 11, MUTED))

    # Gantry crane rail above grid
    rail_y = 84
    card.body.append(f'<line x1="{gx0 - 12}" y1="{rail_y}" x2="{gx0 + 53 * pitch + 8}" y2="{rail_y}" stroke="#30363D" stroke-width="4" stroke-linecap="round"/>')
    card.body.append(f'<line x1="{gx0 - 12}" y1="{rail_y}" x2="{gx0 + 53 * pitch + 8}" y2="{rail_y}" stroke="{BUTTER}" stroke-width="1" stroke-dasharray="10 14" opacity="0.5"/>')

    # Gantry trolley + cable + claw holding a tangerine block
    crane_x = gx0 + 4 if not STATIC else (gx0 + busiest[0] * pitch)
    card.body.append(
        f'<g transform="translate({crane_x if STATIC else gx0},{rail_y - 10})">'
        f'<g class="crane-trolley">'
        f'<rect x="-12" y="0" width="38" height="14" rx="4" fill="{BUTTER}" stroke="#0D1117" stroke-width="1.2"/>'
        f'<circle cx="-4" cy="14" r="3" fill="#A29C94"/>'
        f'<circle cx="18" cy="14" r="3" fill="#A29C94"/>'
        f'<line x1="7" y1="14" x2="7" y2="27" stroke="#A29C94" stroke-width="1.6"/>'
        f'<path d="M1 27 L7 23 L13 27 L11 32 L3 32 Z" fill="none" stroke="{BUTTER}" stroke-width="1.5"/>'
        f'<rect x="2" y="29" width="10" height="10" rx="2" fill="{TANGERINE}"/>'
        f"</g></g>"
    )

    # Month labels along top of grid (min 3-column spacing to prevent overlap)
    seen_months: set[tuple[int, int]] = set()
    last_m_wi = -10
    for wi, w in enumerate(weeks):
        if not w:
            continue
        d0 = dt.date.fromisoformat(w[0]["date"])
        key = (d0.year, d0.month)
        if key not in seen_months and (wi - last_m_wi >= 3) and wi < 51:
            seen_months.add(key)
            last_m_wi = wi
            card.body.append(card.text(gx0 + wi * pitch, gy0 - 10, d0.strftime("%b"), "mono400", 10.5, MUTED))

    # Weekday labels
    for wd_idx, wd_lbl in [(1, "Mon"), (3, "Wed"), (5, "Fri")]:
        card.body.append(card.text(gx0 - 12, gy0 + wd_idx * pitch + 13, wd_lbl, "mono400", 10.5, MUTED, "end"))

    # 53x7 cells grouped column by column
    for wi, w in enumerate(weeks):
        delay = (wi / 53.0) * 8.6  # drops across first 54% of 16s loop
        col_g = [f'<g class="t-col" style="animation-delay:{delay:.2f}s">' if not STATIC else "<g>"]
        for di, d in enumerate(w):
            x = gx0 + wi * pitch
            y = gy0 + di * pitch
            col = heat_color(d["count"], max_c)
            is_today = (wi, di) == today_pos
            if is_today:
                col_g.append(
                    f'<rect class="today-cell" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" '
                    f'fill="{col}" stroke="{TANGERINE}" stroke-width="2.2"/>'
                )
            else:
                col_g.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="4" fill="{col}"/>')
        col_g.append("</g>")
        card.body.append("".join(col_g))

    # Light sweep passing through squares via mask
    if not STATIC:
        card.body.append(
            f'<g mask="url(#gridMask)">'
            f'<g class="grid-sweep"><rect x="0" y="{gy0 - 10}" width="180" height="190" fill="url(#tetrisSweep)" transform="skewX(-18)"/></g>'
            f"</g>"
        )

    # Busiest day tooltip callout (bottom bar so it never collides with cells or crane)
    b_wi, b_di, b_cnt, b_date = busiest
    bx = gx0 + b_wi * pitch + cell / 2
    by = gy0 + b_di * pitch + cell / 2
    b_fmt = dt.date.fromisoformat(b_date).strftime("%b %d") if b_date else "Peak"
    tip_text = f"Busiest day: {b_cnt} contribs ({b_fmt})"
    tip_w = FONTS.measure(tip_text, "mono400", 11.5) + 26
    tip_x = max(76, min(1240 - tip_w, bx - tip_w / 2))
    tip_y = 304
    card.body.append(
        f'<line x1="{bx:.1f}" y1="{by + 9:.1f}" x2="{bx:.1f}" y2="{tip_y}" stroke="{BUTTER}" stroke-width="1.2" stroke-dasharray="3 3"/>'
        f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="4" fill="none" stroke="{BUTTER}" stroke-width="2"/>'
        f'<g transform="translate({tip_x:.1f},{tip_y})">'
        f'<rect width="{tip_w:.1f}" height="28" rx="8" fill="#161B22" stroke="{BUTTER}" stroke-width="1.2"/>'
        f'{card.text(tip_w / 2, 18, tip_text, "mono400", 11.5, BUTTER, "middle")}'
        f"</g>"
    )

    return card.render()


# =============================================================================
# 12. CARD 07: CONTRIBUTION ACTIVITY — 60-DAY 3D EXTRUDED RIBBON (1280 x 370)
# =============================================================================

def _lerp_hex(c1: str, c2: str, t: float) -> str:
    t = max(0.0, min(1.0, t))
    h1, h2 = c1.lstrip("#"), c2.lstrip("#")
    r = int(int(h1[0:2], 16) + (int(h2[0:2], 16) - int(h1[0:2], 16)) * t)
    g = int(int(h1[2:4], 16) + (int(h2[2:4], 16) - int(h1[2:4], 16)) * t)
    b = int(int(h1[4:6], 16) + (int(h2[4:6], 16) - int(h1[4:6], 16)) * t)
    return f"#{r:02X}{g:02X}{b:02X}"


def build_contribution_activity(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 370, "Contribution Activity — 60-Day 3D Ribbon")
    days60 = data["days"][-60:]
    max_c = max((d["count"] for d in days60), default=1) or 1

    card.defs.append(f"""
    <linearGradient id="ribbonFront" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{TANGERINE}" stop-opacity="0.92"/>
      <stop offset="65%" stop-color="#1F6FEB" stop-opacity="0.65"/>
      <stop offset="100%" stop-color="#0D1117" stop-opacity="0.18"/>
    </linearGradient>
    """)

    if not STATIC:
        card.css.append("""
        @keyframes ribbonRise {
          0% { transform: scaleY(0.05); opacity: 0.2; }
          100% { transform: scaleY(1); opacity: 1; }
        }
        .ribbon-wrap { transform-origin: 640px 306px; animation: ribbonRise 1.3s cubic-bezier(.22,.8,.36,1) both; }
        """)

    card.body.append(card.text(36, 44, "Contribution activity", "sans800", 24, TEXT))
    card.body.append(card.text(36, 65, "Last 60 days · 3D extruded activity ribbon", "mono400", 12, MUTED))
    if data["is_sample"]:
        card.body.append(sample_pill(card, 1244, 24))

    # Isometric floor grid
    x0, x1 = 76, 1200
    floor_y = 306
    roof_dx, roof_dy = 22, -20
    grid_lines = []
    for k in range(5):
        gy = floor_y - k * 42
        grid_lines.append(f'<line x1="{x0}" y1="{gy}" x2="{x1 + roof_dx}" y2="{gy}" stroke="#161B22" stroke-width="1"/>')
        val_lbl = int(round((k / 4.0) * max_c))
        grid_lines.append(card.text(x0 - 12, gy + 4, str(val_lbl), "mono400", 10.5, MUTED, "end"))
    # Perspective floor quad
    grid_lines.append(
        f'<polygon points="{x0},{floor_y} {x1},{floor_y} {x1 + roof_dx},{floor_y + roof_dy} {x0 + roof_dx},{floor_y + roof_dy}" '
        f'fill="#161B22" stroke="#26292E" stroke-width="1"/>'
    )
    card.body.append("\n".join(grid_lines))

    # Compute 60 ridge points
    n = len(days60)
    pts: list[tuple[float, float, int, str]] = []
    peak_idx = 0
    for i, d in enumerate(days60):
        px = x0 + (i / max(1, n - 1)) * (x1 - x0)
        py = floor_y - (d["count"] / max_c) * 162 - 6
        pts.append((px, py, d["count"], d["date"]))
        if d["count"] >= pts[peak_idx][2]:
            peak_idx = i

    # Front face polygon
    front_pts = [f"{p[0]:.1f},{p[1]:.1f}" for p in pts] + [f"{x1},{floor_y}", f"{x0},{floor_y}"]
    ribbon_parts = ['<g class="ribbon-wrap">']

    # Back-to-front roof quads shaded butter (#D6B463) to tangerine (#D97A4A) by height
    for i in range(n - 1):
        p1, p2 = pts[i], pts[i + 1]
        avg_h = ((p1[2] + p2[2]) / 2.0) / max_c
        qcol = _lerp_hex(BUTTER, TANGERINE, avg_h)
        ribbon_parts.append(
            f'<polygon points="{p1[0]:.1f},{p1[1]:.1f} {p2[0]:.1f},{p2[1]:.1f} '
            f'{p2[0] + roof_dx:.1f},{p2[1] + roof_dy:.1f} {p1[0] + roof_dx:.1f},{p1[1] + roof_dy:.1f}" '
            f'fill="{qcol}" stroke="{qcol}" stroke-width="0.6"/>'
        )
    # Front face
    ribbon_parts.append(f'<polygon points="{" ".join(front_pts)}" fill="url(#ribbonFront)"/>')
    # Crisp ridge stroke
    ridge_d = "M " + " L ".join(f"{p[0]:.1f},{p[1]:.1f}" for p in pts)
    ribbon_parts.append(f'<path id="ridgePath" d="{ridge_d}" fill="none" stroke="{BUTTER}" stroke-width="2.4" stroke-linejoin="round"/>')
    ribbon_parts.append("</g>")
    card.body.append("\n".join(ribbon_parts))

    # Dot riding the ridge via SMIL animateMotion
    if not STATIC:
        card.body.append(
            f'<g>'
            f'<circle r="9" fill="{BUTTER}" opacity="0.28"/>'
            f'<circle r="4.5" fill="#FFF8DC" stroke="{TANGERINE}" stroke-width="2"/>'
            f'<animateMotion dur="9s" repeatCount="indefinite" path="{ridge_d}"/>'
            f"</g>"
        )

    # Peak tag callout
    pkx, pky, pkc, pkd = pts[peak_idx]
    pk_lbl = f"Peak: {pkc} · {dt.date.fromisoformat(pkd).strftime('%b %d')}"
    pw = FONTS.measure(pk_lbl, "mono400", 11.5) + 22
    tag_x = max(84, min(1210 - pw, pkx - pw / 2))
    tag_y = max(72, pky - 54)
    card.body.append(
        f'<line x1="{pkx:.1f}" y1="{pky:.1f}" x2="{pkx:.1f}" y2="{tag_y + 26}" stroke="{BUTTER}" stroke-width="1.3" stroke-dasharray="3 3"/>'
        f'<circle cx="{pkx:.1f}" cy="{pky:.1f}" r="4.5" fill="{TANGERINE}" stroke="#FFF8DC" stroke-width="1.5"/>'
        f'<g transform="translate({tag_x:.1f},{tag_y:.1f})">'
        f'<rect width="{pw:.1f}" height="26" rx="8" fill="#161B22" stroke="{TANGERINE}" stroke-width="1.3"/>'
        f'{card.text(pw / 2, 17, pk_lbl, "mono400", 11.5, BUTTER, "middle")}'
        f"</g>"
    )

    # Date axis ticks along bottom
    for idx in [0, 15, 30, 45, n - 1]:
        px, _, _, ds = pts[idx]
        lbl = dt.date.fromisoformat(ds).strftime("%b %d")
        card.body.append(card.text(px, floor_y + 26, lbl, "mono400", 11, MUTED, "middle"))

    return card.render()


# =============================================================================
# 13. CARD 08: TROPHY CABINET — 7 AUTO-RANKED 3D METAL TROPHIES (1280 x 340)
# =============================================================================

def _tier_for(val: float, thresholds: tuple[float, float, float]) -> tuple[str, str, float]:
    """Return (metal, rank_label, progress_to_next)."""
    bronze_t, silver_t, gold_t = thresholds
    if val >= gold_t:
        return ("gold", "S", 1.0)
    if val >= silver_t:
        return ("silver", "A+", (val - silver_t) / max(1e-6, gold_t - silver_t))
    if val >= bronze_t:
        return ("bronze", "A", (val - bronze_t) / max(1e-6, silver_t - bronze_t))
    return ("bronze", "B+", min(0.95, val / max(1e-6, bronze_t)))


def build_trophy_cabinet(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 340, "GitHub Trophy Cabinet — 7 Auto-Ranked 3D Trophies")

    metals = {
        "gold": ("#FFF3B8", "#8B949E", "#C2841C", "#7A4F0A", "#3B2404"),
        "silver": ("#FFFFFF", "#D8DEE6", "#9AA3AE", "#5C646E", "#1E2228"),
        "bronze": ("#FFD6B5", "#E09662", "#A85E32", "#693518", "#2B1408"),
    }

    for mname, (c0, c1, c2, c3, _) in metals.items():
        anim_g = ""
        if not STATIC:
            anim_g = (
                '<animate attributeName="x1" values="-40%;40%;-40%" dur="5.5s" repeatCount="indefinite"/>'
                '<animate attributeName="x2" values="60%;140%;60%" dur="5.5s" repeatCount="indefinite"/>'
            )
        card.defs.append(f"""
        <linearGradient id="metal-{mname}" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="{c3}"/>
          <stop offset="28%" stop-color="{c1}"/>
          <stop offset="50%" stop-color="{c0}"/>
          <stop offset="72%" stop-color="{c2}"/>
          <stop offset="100%" stop-color="{c3}"/>
          {anim_g}
        </linearGradient>
        """)

    card.defs.append(f"""
    <linearGradient id="spotGrad" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="{BUTTER}" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="{BUTTER}" stop-opacity="0"/>
    </linearGradient>
    """)

    if not STATIC:
        card.css.append("""
        @keyframes trophyFloat {
          0%, 100% { transform: translateY(0px); }
          50% { transform: translateY(-7px); }
        }
        .t-float { animation: trophyFloat 3.6s ease-in-out infinite; }
        """)

    card.body.append(card.text(36, 44, "Trophy cabinet", "sans800", 24, TEXT))
    card.body.append(card.text(36, 65, "7 auto-ranked metallic trophies by GitHub milestones", "mono400", 12, MUTED))
    if data["is_sample"]:
        card.body.append(sample_pill(card, 1244, 24))

    specs = [
        ("Commits", data["commits"], (100, 220, 350)),
        ("Stars", data["stars"], (10, 40, 120)),
        ("PRs", data["prs"], (10, 25, 60)),
        ("Repos", data["repos"], (8, 15, 30)),
        ("Followers", data["followers"], (5, 25, 100)),
        ("Issues", data["issues"], (8, 15, 40)),
        ("Years", data["years"], (1.0, 2.0, 4.0)),
    ]

    col_w = 170
    start_x = 45
    for idx, (label, val, thresh) in enumerate(specs):
        metal, r_lbl, prog = _tier_for(float(val), thresh)
        cx = start_x + idx * col_w + col_w / 2
        _, c1, _, _, engrave = metals[metal]
        val_str = f"{val}y" if label == "Years" else fmt_num(int(val))

        # Overhead spotlight cone
        card.body.append(
            f'<polygon points="{cx - 18:.1f},82 {cx + 18:.1f},82 {cx + 58:.1f},246 {cx - 58:.1f},246" fill="url(#spotGrad)"/>'
        )
        card.body.append(f'<rect x="{cx - 20:.1f}" y="79" width="40" height="4" rx="2" fill="{c1}" opacity="0.7"/>')

        # 3D Pedestal
        py = 232
        card.body.append(
            f'<polygon points="{cx - 48:.1f},{py} {cx + 48:.1f},{py} {cx + 38:.1f},{py - 12} {cx - 38:.1f},{py - 12}" fill="#30363D"/>'
            f'<rect x="{cx - 48:.1f}" y="{py}" width="96" height="14" rx="2" fill="#161B22" stroke="#30363D" stroke-width="1"/>'
        )

        # Floating 3D metal trophy cup
        delay = idx * 0.35
        cup = (
            f'<g class="t-float" style="animation-delay:{delay:.2f}s">'
            # Handles
            f'<path d="M{cx - 25:.1f},128 C{cx - 42:.1f},128 {cx - 42:.1f},160 {cx - 20:.1f},162" fill="none" stroke="url(#metal-{metal})" stroke-width="4.5" stroke-linecap="round"/>'
            f'<path d="M{cx + 25:.1f},128 C{cx + 42:.1f},128 {cx + 42:.1f},160 {cx + 20:.1f},162" fill="none" stroke="url(#metal-{metal})" stroke-width="4.5" stroke-linecap="round"/>'
            # Cup body
            f'<path d="M{cx - 26:.1f},118 H{cx + 26:.1f} L{cx + 20:.1f},164 C{cx + 18:.1f},178 {cx + 8:.1f},184 {cx:.1f},184 C{cx - 8:.1f},184 {cx - 18:.1f},178 {cx - 20:.1f},164 Z" fill="url(#metal-{metal})"/>'
            # Top rim ellipse
            f'<ellipse cx="{cx:.1f}" cy="118" rx="26" ry="5.5" fill="{c1}" stroke="#FFFFFF" stroke-opacity="0.4" stroke-width="1"/>'
            # Stem & base
            f'<rect x="{cx - 5:.1f}" y="182" width="10" height="18" fill="url(#metal-{metal})"/>'
            f'<ellipse cx="{cx:.1f}" cy="202" rx="18" ry="5" fill="url(#metal-{metal})"/>'
            # Engraved rank
            f'{card.text(cx, 159, r_lbl, "sans800", 24, engrave, "middle")}'
            f"</g>"
        )
        card.body.append(cup)

        # Metric label, value & progress bar
        card.body.append(card.text(cx, 268, label, "mono400", 11, MUTED, "middle"))
        card.body.append(card.text(cx, 289, val_str, "sans700", 16, TEXT, "middle"))
        bar_w = 104
        bx = cx - bar_w / 2
        card.body.append(
            f'<rect x="{bx:.1f}" y="302" width="{bar_w}" height="6" rx="3" fill="#161B22"/>'
            f'<rect x="{bx:.1f}" y="302" width="{max(8, bar_w * prog):.1f}" height="6" rx="3" fill="{c1}"/>'
        )

    return card.render()


# =============================================================================
# 14. CARD 09: GITHUB ACHIEVEMENTS — HEXAGON BADGES (1280 x 310)
# =============================================================================

def _hex_points(cx: float, cy: float, r: float) -> str:
    pts = []
    for k in range(6):
        a = math.radians(60 * k - 30)
        pts.append(f"{cx + r * math.cos(a):.1f},{cy + r * math.sin(a):.1f}")
    return " ".join(pts)


def _achievement_glyph(slug: str, col: str) -> str:
    """Original drawn SVG glyphs centered at (0, 0) within ~44x44."""
    if slug == "pull-shark":
        return f'<path d="M-18,12 C-12,-8 2,-18 14,-18 C8,-6 10,4 18,12 L4,10 L-2,16 L-6,10 Z" fill="{col}"/>'
    if slug == "quickdraw":
        return f'<path d="M4,-20 L-12,2 L0,2 L-5,20 L14,-3 L2,-3 Z" fill="{col}"/>'
    if slug == "yolo":
        return f'<path d="M0,-20 C10,-10 12,4 8,14 L0,8 L-8,14 C-12,4 -10,-10 0,-20 Z" fill="{col}"/><circle cx="0" cy="-4" r="3.5" fill="{BG}"/>'
    if slug == "pair-extraordinaire":
        return f'<circle cx="-9" cy="-4" r="7" fill="{col}"/><circle cx="9" cy="-4" r="7" fill="{col}" opacity="0.82"/><path d="M-18,14 C-18,6 -2,6 -2,14 M2,14 C2,6 18,6 18,14" stroke="{col}" stroke-width="3.2" fill="none" stroke-linecap="round"/>'
    if slug == "starstruck":
        return f'<path d="M0,-20 L5.5,-6 L20,-5 L8.5,4.5 L12,19 L0,11 L-12,19 L-8.5,4.5 L-20,-5 L-5.5,-6 Z" fill="{col}"/>'
    # galaxy-brain / default
    return f'<circle cx="0" cy="0" r="7" fill="{col}"/><ellipse cx="0" cy="0" rx="19" ry="7" fill="none" stroke="{col}" stroke-width="2.2" transform="rotate(30)"/><ellipse cx="0" cy="0" rx="19" ry="7" fill="none" stroke="{col}" stroke-width="2.2" transform="rotate(-30)"/>'


def build_achievements(data: dict[str, Any]) -> str:
    card = CardBuilder(1280, 310, "GitHub Achievements — Hexagon Badges")
    items = data["achievements"][:6]
    accents = [TANGERINE, BUTTER, SAGE, BLUSH, TANGERINE, BUTTER]

    if not STATIC:
        card.css.append("""
        @keyframes hexSpinIn {
          0%   { transform: scaleX(0.05) rotate(-14deg); opacity: 0; }
          14%  { transform: scaleX(1) rotate(0deg); opacity: 1; }
          72%  { transform: scaleX(1); opacity: 1; }
          80%  { transform: scaleX(0.08); opacity: 0.9; }
          88%, 100% { transform: scaleX(1); opacity: 1; }
        }
        .hex-badge { animation: hexSpinIn 9s ease-in-out infinite; }
        """)

    card.body.append(card.text(36, 44, "GitHub achievements", "sans800", 24, TEXT))
    card.body.append(card.text(36, 65, "Earned milestones & tier multipliers", "mono400", 12, MUTED))
    if data["is_sample"]:
        card.body.append(sample_pill(card, 1244, 24))

    n = len(items)
    spacing = 1160 / max(1, n)
    for idx, ach in enumerate(items):
        cx = 60 + spacing * idx + spacing / 2
        cy = 166
        col = accents[idx % len(accents)]
        delay = idx * 0.55

        badge = (
            f'<g class="hex-badge" style="transform-origin:{cx:.1f}px {cy}px;animation-delay:{delay:.2f}s">'
            f'<polygon points="{_hex_points(cx, cy, 62)}" fill="#161B22" stroke="{col}" stroke-width="2.4"/>'
            f'<polygon points="{_hex_points(cx, cy, 52)}" fill="{col}" fill-opacity="0.12" stroke="{col}" stroke-opacity="0.35" stroke-width="1"/>'
            f'<g transform="translate({cx:.1f},{cy})">{_achievement_glyph(ach["slug"], col)}</g>'
            # Tier chip (x2 / x3 / x1)
            f'<g transform="translate({cx + 26:.1f},{cy + 30})">'
            f'<rect width="34" height="22" rx="11" fill="{col}" stroke="{BG}" stroke-width="2"/>'
            f'{card.text(17, 15, ach["tier"], "mono400", 11.5, "#0F1012", "middle")}'
            f"</g>"
            f"</g>"
        )
        card.body.append(badge)
        card.body.append(card.text(cx, 256, ach["name"], "sans700", 15, TEXT, "middle"))
        card.body.append(card.text(cx, 276, ach["desc"], "mono400", 11, MUTED, "middle"))

    return card.render()


# =============================================================================
# 15. CARD 10a–10d: COMPETITIVE PROGRAMMING (4 x 630 x 220 solid cards)
# =============================================================================

def build_cp_card(cp: dict[str, Any], idx: int) -> str:
    card = CardBuilder(630, 224, f"{cp['name']} — Highlights")
    is_lc = (cp["id"] == "leetcode")
    bg_fill, border_col = "#0D1117", "#30363D"
    fg, sub = "#C9D1D9", "#8B949E"
    acc = "#3FB950"

    card.body.append(f'<rect x="28" y="24" width="34" height="34" rx="8" fill="#161B22" stroke="#30363D" stroke-width="1"/>')
    card.body.append(icon_svg(cp["id"], 36, 32, 18, "#58A6FF"))
    card.body.append(card.text(74, 40, cp["name"], "sans700", 18, fg))
    card.body.append(card.text(74, 57, cp["handle"], "mono400", 11.5, sub))

    if is_lc:
        card.body.append(card.text(28, 118, "10 solved", "sans700", 34, fg))
        card.body.append(card.text(28, 141, "Difficulty breakdown · active practice", "mono400", 12, sub))
        bw = 574
        card.body.append(f'<rect x="28" y="162" width="{bw * 0.50 - 3:.1f}" height="8" rx="4" fill="{acc}"/>')
        card.body.append(f'<rect x="{28 + bw * 0.50:.1f}" y="162" width="{bw * 0.40 - 3:.1f}" height="8" rx="4" fill="#8B949E"/>')
        card.body.append(f'<rect x="{28 + bw * 0.90:.1f}" y="162" width="{bw * 0.10:.1f}" height="8" rx="4" fill="#5C6270"/>')
        card.body.append(card.text(28, 192, "5 Easy", "mono400", 12, acc))
        card.body.append(card.text(315, 192, "4 Medium", "mono400", 12, "#B1BAC4", "middle"))
        card.body.append(card.text(602, 192, "1 Hard", "mono400", 12, sub, "end"))
    else:
        rows = [
            ("Code Cubicle 6.0 (Geekroom)", "Top 1% · 15/1,631"),
            ("HackIndia Cloudinary AI 2026", "Top 1.1% · 10/879"),
            ("FAR AWAY 2026 (Zuup)", "Top 6% · 250/4,000+"),
            ("Smart India Hackathon 2026", "Internal select"),
        ]
        ry = 94
        for r_idx, (ev, res) in enumerate(rows):
            card.body.append(card.text(28, ry, ev, "sans500", 13.5, fg))
            card.body.append(card.text(602, ry, res, "mono400", 12, "#3FB950" if r_idx < 2 else "#58A6FF", "end"))
            if r_idx < len(rows) - 1:
                card.body.append(f'<line x1="28" y1="{ry + 11}" x2="602" y2="{ry + 11}" stroke="#C9D1D9" stroke-opacity="0.07" stroke-width="1"/>')
            ry += 31

    return card.render(bg_fill=bg_fill, border_color=border_col, radius=16)


# =============================================================================
# 16. CARD 11a–11d: PINNED-REPO PROJECT CARDS (4 x 630 x 235 solid cards)
# =============================================================================

def build_project_card(proj: dict[str, Any], idx: int) -> str:
    card = CardBuilder(630, 224, f"Project — {proj['repo']}")
    bg_fill, border_col = "#0D1117", "#30363D"
    fg, sub_fg = "#C9D1D9", "#8B949E"
    chip_bg, chip_bd = "#161B22", "#30363D"

    card.body.append(
        f'<g transform="translate(28,28)">'
        f'<path d="M2 2.5A2.5 2.5 0 0 1 4.5 0h10.5v16H4.5a1 1 0 0 0-1 1h11.5v1.5H4.5A2.5 2.5 0 0 1 2 16V2.5z" fill="{sub_fg}"/>'
        f"</g>"
    )
    card.body.append(card.text(54, 44, proj["repo"], "sans700", 21, fg))

    metric = proj.get("metric", "")
    if metric:
        mw = FONTS.measure(metric, "mono400", 11.5) + 20
        m_col = "#3FB950" if idx in (0, 1) else "#58A6FF"
        card.body.append(
            f'<g transform="translate({602 - mw:.1f},24)">'
            f'<rect width="{mw:.1f}" height="24" rx="6" fill="{chip_bg}" stroke="{chip_bd}" stroke-width="1"/>'
            f'{card.text(mw / 2, 16, metric, "mono400", 11.5, m_col, "middle")}'
            f"</g>"
        )

    desc_lines = FONTS.wrap(proj["desc"], "sans500", 14.5, 572, max_lines=2)
    dy = 84
    for line in desc_lines:
        card.body.append(card.text(28, dy, line, "sans500", 14.5, sub_fg))
        dy += 23

    card.body.append('<line x1="28" y1="142" x2="602" y2="142" stroke="#C9D1D9" stroke-opacity="0.08" stroke-width="1"/>')

    cx = 28.0
    cy = 164.0
    lang_w = FONTS.measure(proj["lang"], "mono400", 12) + 32
    card.body.append(
        f'<g transform="translate({cx:.1f},{cy:.1f})">'
        f'<rect width="{lang_w:.1f}" height="30" rx="8" fill="#161B22" stroke="#30363D" stroke-width="1"/>'
        f'<circle cx="14" cy="15" r="4" fill="#3FB950"/>'
        f'{card.text(24, 19.5, proj["lang"], "mono400", 12, fg)}'
        f"</g>"
    )
    cx += lang_w + 8

    for tid in proj["tech"][:4]:
        ic = ICONS.get(tid, ICONS["github"])
        lbl = ic["title"]
        cw = FONTS.measure(lbl, "mono400", 11.5) + 34
        if cx + cw > 604:
            break
        card.body.append(
            f'<g transform="translate({cx:.1f},{cy:.1f})">'
            f'<rect width="{cw:.1f}" height="30" rx="8" fill="{chip_bg}" stroke="{chip_bd}" stroke-width="1"/>'
            f'{icon_svg(tid, 9, 7.5, 15, "#B1BAC4")}'
            f'{card.text(29, 19, lbl, "mono400", 11.5, "#B1BAC4")}'
            f"</g>"
        )
        cx += cw + 8

    return card.render(bg_fill=bg_fill, border_color=border_col, radius=16)


# =============================================================================
# 17. CARD 12a–12g: SEVEN LINK BUTTONS (172 x 68 each)
# =============================================================================

def build_link_button(link: dict[str, Any], idx: int) -> str:
    card = CardBuilder(172, 60, f"Link — {link['label']}")
    lid = link["id"]
    tw = FONTS.measure(link["label"], "sans700", 14)
    total_w = 18 + 9 + tw
    sx = (172 - total_w) / 2.0

    if lid == "resume":
        card.body.append(icon_svg(lid, sx, 21, 18, "#0D1117"))
        card.body.append(card.text(sx + 27, 35, link["label"], "sans700", 14, "#0D1117"))
        return card.render(bg_fill="#C9D1D9", border_color="#B1BAC4", radius=12)

    card.defs.append("""
    <linearGradient id="btnSurf" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#161B22"/>
      <stop offset="100%" stop-color="#161B22"/>
    </linearGradient>
    """)
    card.body.append('<rect x="1" y="1" width="170" height="58" rx="12" fill="url(#btnSurf)"/>')
    card.body.append('<line x1="14" y1="2" x2="158" y2="2" stroke="#FFFFFF" stroke-opacity="0.09" stroke-width="1"/>')
    ic_col = "#58A6FF" if lid == "portfolio" else ("#3FB950" if lid == "leetcode" else "#B1BAC4")
    card.body.append(icon_svg(lid, sx, 21, 18, ic_col))
    card.body.append(card.text(sx + 27, 35, link["label"], "sans700", 14, "#C9D1D9"))
    return card.render(bg_fill="#0D1117", border_color="#30363D", radius=12)


# =============================================================================
# 18. CARD 13: MONOSPACE FOOTER (1280 x 94)
# =============================================================================

def build_footer() -> str:
    card = CardBuilder(1280, 94, "Footer")
    msg = "Thanks for stopping by — let's build something that scales."
    tw = FONTS.measure(msg, "mono400", 20)
    sx = (1280 - tw - 16) / 2.0
    steps = len(msg)

    if not STATIC:
        card.defs.append(
            f'<clipPath id="footClip"><rect class="f-clip" x="{sx:.1f}" y="24" width="0" height="44"/></clipPath>'
        )
        card.css.append(f"""
        @keyframes footType {{
          0%, 5%   {{ width: 0px; }}
          55%, 88% {{ width: {tw + 4:.1f}px; }}
          96%, 100%{{ width: 0px; }}
        }}
        @keyframes footCur {{
          0%, 5%   {{ transform: translateX(0px); }}
          55%, 88% {{ transform: translateX({tw + 6:.1f}px); }}
          96%, 100%{{ transform: translateX(0px); }}
        }}
        @keyframes blink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
        .f-clip {{ animation: footType 10s steps({steps}) infinite; }}
        .f-cur-g {{ animation: footCur 10s steps({steps}) infinite; }}
        .f-cur {{ animation: blink 0.85s steps(1) infinite; }}
        """)
        card.defs.append("""
        <linearGradient id="footColorFlow" x1="0%" y1="0%" x2="100%" y2="0%">
          <stop offset="0%" stop-color="#3FB950"/>
          <stop offset="50%" stop-color="#58A6FF"/>
          <stop offset="100%" stop-color="#7EE787"/>
          <animate attributeName="x1" values="0%;-100%;0%" dur="6s" repeatCount="indefinite"/>
          <animate attributeName="x2" values="100%;200%;100%" dur="6s" repeatCount="indefinite"/>
        </linearGradient>
        """)
        card.body.append(f'<g clip-path="url(#footClip)">{card.text(sx, 54, msg, "mono400", 20, "url(#footColorFlow)")}</g>')
        card.body.append(
            f'<g class="f-cur-g">'
            f'<rect class="f-cur" x="{sx:.1f}" y="36" width="11" height="22" rx="2" fill="#3FB950"/>'
            f"</g>"
        )
    else:
        card.body.append(card.text(sx, 54, msg, "mono400", 20, TEXT))
        card.body.append(f'<rect x="{sx + tw + 6:.1f}" y="36" width="11" height="22" rx="2" fill="{TANGERINE}"/>')

    return card.render(radius=16)


# =============================================================================
# 19. MAIN ENTRYPOINT
# =============================================================================

def main() -> None:
    CARDS_DIR.mkdir(parents=True, exist_ok=True)
    for old in CARDS_DIR.glob("*.svg"):
        old.unlink()
    data = fetch_github_data()

    outputs: dict[str, str] = {
        "01-header.svg": build_header(data),
        "02-about.svg": build_about(data),
        "03-tech-stack.svg": build_tech_stack(),
        "04a-github-stats.svg": build_github_stats(data),
        "04b-languages.svg": build_languages(data),
        "05-streak.svg": build_streak(data),
        "06-contribution-tetris.svg": build_contribution_tetris(data),
        "07-contribution-activity.svg": build_contribution_activity(data),
        "08-trophy-cabinet.svg": build_trophy_cabinet(data),
        "09-achievements.svg": build_achievements(data),
        "13-footer.svg": build_footer(),
    }

    for i, cp in enumerate(PROFILE["cp"][:4]):
        outputs[f"10{chr(97 + i)}-cp-{cp['id']}.svg"] = build_cp_card(cp, i)

    for i, proj in enumerate(PROFILE["projects"][:4]):
        outputs[f"11{chr(97 + i)}-project-{i + 1}.svg"] = build_project_card(proj, i)

    for i, link in enumerate(PROFILE["links"][:7]):
        outputs[f"12{chr(97 + i)}-btn-{link['id']}.svg"] = build_link_button(link, i)

    for fname, svg in sorted(outputs.items()):
        out_path = CARDS_DIR / fname
        out_path.write_text(svg, encoding="utf-8")
        print(f"Wrote {out_path.name} ({len(svg):,} bytes)")

    print(f"Done: {len(outputs)} SVG cards written to {CARDS_DIR} (STATIC={int(STATIC)}, sample={data['is_sample']})")


if __name__ == "__main__":
    main()
