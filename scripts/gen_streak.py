#!/usr/bin/env python3
"""Render a self-hosted streak card (streak.svg) from the public GitHub API.

No third-party services: the SVG lives in the repo, so it always loads.
Run locally:  python scripts/gen_streak.py
In CI:        GITHUB_TOKEN is picked up automatically for a higher rate limit.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import urllib.error
import urllib.request
from pathlib import Path

USER = "McCerber7"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "streak.svg"
GRAPHQL = "https://api.github.com/graphql"

ACCENT = "#4CC9F0"
GLOW = "#8BE9FF"
DIM = "#7F93AD"
TEXT = "#C9D6E8"
BORDER = "#1E4570"
TRACK = "#122A45"

MONO = "'Cascadia Code', 'JetBrains Mono', 'Fira Code', Consolas, 'Courier New', monospace"

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!) {
  user(login: $login) {
    contributionsCollection(from: $from, to: $to) {
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
  }
}
"""


def esc(value: str) -> str:
    return (
        str(value)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def fetch_days() -> list[tuple[dt.date, int]]:
    token = os.environ.get("GITHUB_TOKEN")
    if not token:
        raise SystemExit("GITHUB_TOKEN is required to read contribution data")

    now = dt.datetime.now(dt.timezone.utc)
    start = now - dt.timedelta(days=365)
    payload = json.dumps(
        {
            "query": QUERY,
            "variables": {
                "login": USER,
                "from": start.isoformat().replace("+00:00", "Z"),
                "to": now.isoformat().replace("+00:00", "Z"),
            },
        }
    ).encode()

    req = urllib.request.Request(
        GRAPHQL,
        data=payload,
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": f"{USER}-profile-streak",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)

    if "errors" in data:
        raise SystemExit(f"GraphQL error: {data['errors']}")

    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    days: list[tuple[dt.date, int]] = []
    for week in weeks:
        for day in week["contributionDays"]:
            days.append((dt.date.fromisoformat(day["date"]), day["contributionCount"]))
    return days


def streaks(days: list[tuple[dt.date, int]]) -> dict:
    today = dt.datetime.now(dt.timezone.utc).date()
    # GitHub marks a day idle only when it is strictly before today
    active = [(d, n) for d, n in days if n > 0]

    longest = cur = 0
    prev: dt.date | None = None
    for d, _ in active:
        if prev is not None and (d - prev).days == 1:
            cur += 1
        else:
            cur = 1
        longest = max(longest, cur)
        prev = d

    # current streak: walk back from the most recent active day
    current = 0
    if active:
        last = active[-1][0]
        # a streak is still "current" if the last contribution was today or yesterday
        if (today - last).days <= 1:
            current = 1
            dates = {d for d, _ in active}
            d = last
            while (d - dt.timedelta(days=1)) in dates:
                d -= dt.timedelta(days=1)
                current += 1

    total = sum(n for _, n in active)
    return {
        "current": current,
        "longest": longest,
        "total": total,
        "active_days": len(active),
    }


def render(s: dict) -> str:
    W, H = 900, 150
    cells = [
        ("CURRENT STREAK", f'{s["current"]}d'),
        ("LONGEST STREAK", f'{s["longest"]}d'),
        ("TOTAL CONTRIB.", str(s["total"])),
        ("ACTIVE DAYS", f'{s["active_days"]}/365'),
    ]

    parts: list[str] = []
    parts.append(
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" '
        f'viewBox="0 0 {W} {H}" role="img" aria-label="Contribution streak for {USER}">'
    )
    parts.append(
        "<defs>"
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        f'<stop offset="0%" stop-color="#0A1A2E"/>'
        f'<stop offset="55%" stop-color="#0B1423"/>'
        f'<stop offset="100%" stop-color="#081220"/>'
        "</linearGradient>"
        '<linearGradient id="rim" x1="0" y1="0" x2="1" y2="0">'
        f'<stop offset="0%" stop-color="{ACCENT}" stop-opacity="0"/>'
        f'<stop offset="35%" stop-color="{ACCENT}" stop-opacity="0.85"/>'
        f'<stop offset="65%" stop-color="{GLOW}" stop-opacity="1"/>'
        f'<stop offset="100%" stop-color="{ACCENT}" stop-opacity="0"/>'
        "</linearGradient>"
        "</defs>"
    )
    parts.append(f"<style>.m {{ font-family: {MONO}; }}</style>")
    parts.append(
        f'<rect x="1" y="1" width="{W - 2}" height="{H - 2}" rx="12" '
        f'fill="url(#bg)" stroke="{BORDER}" stroke-width="2" />'
    )
    parts.append(
        f'<path d="M14,1.5 H{W - 14} A12,12 0 0 1 {W - 1.5},14" fill="none" '
        f'stroke="url(#rim)" stroke-width="2" />'
    )
    parts.append(f'<line x1="2" y1="44" x2="{W - 2}" y2="44" stroke="#173552" stroke-width="1.5" />')
    parts.append(
        f'<text x="30" y="30" class="m" font-size="13" fill="{ACCENT}">'
        f"mccerber7@github:~$ ./streak.sh</text>"
    )

    col_w = (W - 60) / len(cells)
    for i, (label, value) in enumerate(cells):
        x = 30 + i * col_w
        parts.append(
            f'<text x="{x:.0f}" y="76" class="m" font-size="10" fill="{DIM}" '
            f'letter-spacing="2">{label}</text>'
        )
        parts.append(
            f'<text x="{x:.0f}" y="118" class="m" font-size="30" font-weight="700" '
            f'fill="{GLOW}">{esc(value)}</text>'
        )
        if i:
            parts.append(
                f'<line x1="{x - 18:.0f}" y1="62" x2="{x - 18:.0f}" y2="124" '
                f'stroke="{TRACK}" stroke-width="1.5" />'
            )

    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    data = fetch_days()
    stats = streaks(data)
    OUT.write_text(render(stats), encoding="utf-8", newline="\n")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes) :: {stats}")


if __name__ == "__main__":
    main()
