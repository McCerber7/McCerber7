#!/usr/bin/env python3
"""Render a terminal-style stats card (stats.svg) from the public GitHub API.

No third-party services: the SVG lives in the repo, so it always loads.
Run locally:  python scripts/gen_stats.py
In CI:        GITHUB_TOKEN is picked up automatically for a higher rate limit.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.request
from pathlib import Path

USER = "McCerber7"
API = "https://api.github.com"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "stats.svg"

GREEN = "#4CC9F0"
DIM = "#7F93AD"
TEXT = "#C9D6E8"
BG = "#0A1A2E"
BORDER = "#1E4570"
TRACK = "#122A45"
ACCENT_2 = "#5B8DEF"
GLOW = "#8BE9FF"

MONO = "'Cascadia Code', 'JetBrains Mono', 'Fira Code', Consolas, 'Courier New', monospace"


def get(url: str):
    req = urllib.request.Request(
        url,
        headers={
            "Accept": "application/vnd.github+json",
            "User-Agent": f"{USER}-profile-stats",
        },
    )
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def esc(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def collect() -> dict:
    user = get(f"{API}/users/{USER}")
    repos = get(f"{API}/users/{USER}/repos?per_page=100&sort=pushed")

    own = [r for r in repos if not r["fork"] and r["name"] != USER]

    langs: dict[str, int] = {}
    for repo in own:
        for name, size in get(repo["languages_url"]).items():
            langs[name] = langs.get(name, 0) + size

    total = sum(langs.values()) or 1
    top = sorted(langs.items(), key=lambda kv: kv[1], reverse=True)[:4]

    created = dt.datetime.fromisoformat(user["created_at"].replace("Z", "+00:00"))
    years = max(1, (dt.datetime.now(dt.timezone.utc) - created).days // 365)

    return {
        "repos": len(own),
        "stars": sum(r["stargazers_count"] for r in own),
        "followers": user["followers"],
        "years": years,
        "langs": [(name, size / total * 100) for name, size in top],
        "updated": dt.date.today().isoformat(),
    }


def render(data: dict) -> str:
    W, H = 900, 210
    left_x, right_x = 36, 470
    rows = [104, 132, 160, 188]

    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="GitHub stats for {USER}">'
    )
    parts.append(
        "<defs>"
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="#0A1A2E"/>'
        f'<stop offset="55%" stop-color="#0B1423"/>'
        f'<stop offset="100%" stop-color="#081220"/>'
        "</linearGradient>"
        '<linearGradient id="rim" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{GREEN}" stop-opacity="0"/>'
        f'<stop offset="25%" stop-color="{GREEN}" stop-opacity="0.85"/>'
        f'<stop offset="60%" stop-color="{GLOW}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{ACCENT_2}" stop-opacity="0"/>'
        "</linearGradient>"
        '<linearGradient id="bar" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{GLOW}"/>'
        f'<stop offset="100%" stop-color="{GREEN}"/>'
        "</linearGradient>"
        '<filter id="neon" x="-20%" y="-40%" width="140%" height="180%">'
        '<feGaussianBlur stdDeviation="3" result="b"/>'
        "<feMerge><feMergeNode in=\"b\"/><feMergeNode in=\"SourceGraphic\"/></feMerge>"
        "</filter>"
        "</defs>"
    )
    parts.append(
        "<style>"
        f".m {{ font-family: {MONO}; }}"
        "</style>"
    )
    parts.append(
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" '
        f'fill="url(#bg)" stroke="{BORDER}" stroke-width="2" />'
    )
    parts.append(
        f'<path d="M14,1.5 H{W - 14} A12,12 0 0 1 {W - 1.5},14" fill="none" '
        f'stroke="url(#rim)" stroke-width="2" />'
    )
    parts.append(f'<line x1="2" y1="48" x2="{W - 2}" y2="48" stroke="#173552" stroke-width="1.5" />')

    parts.append(
        f'<text x="{left_x}" y="31" class="m" font-size="13" fill="{GREEN}">'
        f"mccerber7@github:~$ ./stats.sh</text>"
    )
    parts.append(
        f'<text x="{W - 36}" y="31" class="m" font-size="11" fill="{DIM}" '
        f'text-anchor="end">updated {esc(data["updated"])}</text>'
    )

    parts.append(
        f'<text x="{left_x}" y="76" class="m" font-size="11" fill="{DIM}" '
        f'letter-spacing="2">STATS</text>'
    )
    stats = [
        ("REPOS", data["repos"]),
        ("STARS", data["stars"]),
        ("FOLLOWERS", data["followers"]),
        ("ON GITHUB", f'{data["years"]}y'),
    ]
    for (label, value), y in zip(stats, rows):
        parts.append(
            f'<text x="{left_x}" y="{y}" class="m" font-size="12" fill="{DIM}">{label}</text>'
        )
        parts.append(
            f'<text x="{left_x + 150}" y="{y}" class="m" font-size="17" font-weight="700" '
            f'fill="{GREEN}">{esc(value)}</text>'
        )

    parts.append(
        f'<text x="{right_x}" y="76" class="m" font-size="11" fill="{DIM}" '
        f'letter-spacing="2">TOP LANGUAGES</text>'
    )

    bar_x, bar_w, bar_h = right_x + 100, 230, 9
    for (name, pct), y in zip(data["langs"], rows):
        parts.append(
            f'<text x="{right_x}" y="{y}" class="m" font-size="13" fill="{TEXT}">{esc(name)}</text>'
        )
        parts.append(
            f'<rect x="{bar_x}" y="{y - bar_h}" width="{bar_w}" height="{bar_h}" rx="4" fill="{TRACK}" />'
        )
        filled = max(4, round(bar_w * pct / 100))
        parts.append(
            f'<rect x="{bar_x}" y="{y - bar_h}" width="{filled}" height="{bar_h}" rx="4" fill="url(#bar)" />'
        )
        parts.append(
            f'<text x="{bar_x + bar_w + 14}" y="{y}" class="m" font-size="12" fill="{DIM}">'
            f"{pct:.1f}%</text>"
        )

    parts.append(
        f'<text x="{W - 36}" y="{H - 18}" class="m" font-size="11" fill="{DIM}" '
        f'text-anchor="end">// C# · JS · Java · reverse engineering</text>'
    )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    data = collect()
    OUT.write_text(render(data), encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
