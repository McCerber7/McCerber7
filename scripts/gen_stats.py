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

GREEN = "#39FF14"
DIM = "#8B949E"
TEXT = "#C9D1D9"
BG = "#0D1117"
BORDER = "#30363D"
TRACK = "#161B22"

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
        "<style>"
        f".m {{ font-family: {MONO}; }}"
        "</style>"
    )
    parts.append(
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="10" '
        f'fill="{BG}" stroke="{BORDER}" stroke-width="2" />'
    )
    parts.append(f'<line x1="2" y1="48" x2="{W - 2}" y2="48" stroke="#1E3A24" stroke-width="2" />')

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
            f'<rect x="{bar_x}" y="{y - bar_h}" width="{bar_w}" height="{bar_h}" rx="2" fill="{TRACK}" />'
        )
        filled = max(2, round(bar_w * pct / 100))
        parts.append(
            f'<rect x="{bar_x}" y="{y - bar_h}" width="{filled}" height="{bar_h}" rx="2" fill="{GREEN}" />'
        )
        parts.append(
            f'<text x="{bar_x + bar_w + 14}" y="{y}" class="m" font-size="12" fill="{DIM}">'
            f"{pct:.1f}%</text>"
        )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    data = collect()
    OUT.write_text(render(data), encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")


if __name__ == "__main__":
    main()
