#!/usr/bin/env python3
"""Render ledger.svg, the merged pull request board for the profile README.

The numbers come from tools/merged.json, a snapshot of the GitHub API taken
with `gh`, so the file can be regenerated without network access:

    python tools/merge-ledger.py

merged.json keeps the merged pull requests (number, repository, title, merge
date, who pressed merge, line counts) and `field`, the state of every pull
request opened so far, in creation order.
"""

from __future__ import annotations

import json
import pathlib
from xml.sax.saxutils import escape

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "tools" / "merged.json"
OUT = ROOT / "ledger.svg"

INK = "#e8eef4"
MUTED = "#8496a8"
DIM = "#5d6f80"
LINE = "#1a2530"
PANEL = "#0d141b"
CYAN = "#22d3ee"
PINK = "#f75c7e"
GREEN = "#3fb950"
RED = "#f85149"

REPO_COLOUR = {
    "nyx-space/hifitime": CYAN,
    "ps5-payload-dev/sdk": PINK,
    "NASA-AMMOS/3DTilesRendererJS": GREEN,
}

MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, monospace"
SANS = "'Segoe UI', 'Helvetica Neue', Helvetica, Arial, sans-serif"


def shorten(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "\u2026"


def day(iso: str) -> str:
    # 2026-11-05T12:06:39Z -> 05 NOV 2026
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN",
              "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    y, m, d = iso[0:4], int(iso[5:7]), iso[8:10]
    return f"{d} {months[m - 1]} {y}"


def build() -> str:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    prs = sorted(data["merged"], key=lambda p: p["merged_at"])
    counts = data["counts"]
    field = data["field"]

    added = sum(p["additions"] for p in prs)
    removed = sum(p["deletions"] for p in prs)
    files = sum(p["files"] for p in prs)
    first = day(prs[0]["merged_at"])
    as_of = day(data["as_of"])
    extra = (len(prs) - 4) * 93
    height = 522 + extra

    keepers: dict[str, int] = {}
    for p in prs:
        keepers[p["merged_by"]] = keepers.get(p["merged_by"], 0) + 1
    merged_by = "  ".join(
        f"{name}{' x' + str(n) if n > 1 else ''}" for name, n in keepers.items()
    )

    tiles = []
    y0 = 62
    for pr in prs:
        colour = REPO_COLOUR.get(pr["repo"], CYAN)
        repo = pr["repo"]
        title = shorten(pr["title"], 76)
        deltas = []
        if pr["additions"]:
            deltas.append(f'<tspan fill="{GREEN}">+{pr["additions"]}</tspan>')
        if pr["deletions"]:
            deltas.append(f'<tspan fill="{RED}">\u2212{pr["deletions"]}</tspan>')
        if not deltas:
            deltas.append(f'<tspan fill="{DIM}">0</tspan>')
        delta_svg = "  ".join(deltas)
        tiles.append(
            f"""
  <g>
    <rect x="352" y="{y0}" width="616" height="80" rx="12" fill="{PANEL}" stroke="{LINE}"/>
    <rect x="352" y="{y0}" width="3" height="80" rx="1.5" fill="{colour}"/>
    <text x="380" y="{y0 + 27}" font-family="{MONO}" font-size="12.5" letter-spacing="0.6"
          fill="{colour}">{escape(repo)}<tspan fill="{DIM}">  #{pr['number']}</tspan></text>
    <text x="948" y="{y0 + 27}" text-anchor="end" font-family="{MONO}" font-size="11"
          letter-spacing="1.2" fill="{DIM}">{day(pr['merged_at'])}</text>
    <text x="380" y="{y0 + 54}" font-family="{SANS}" font-size="16" fill="{INK}">{escape(title)}</text>
    <text x="948" y="{y0 + 54}" text-anchor="end" font-family="{MONO}" font-size="12">
      {delta_svg}
    </text>
  </g>"""
        )
        y0 += 93

    stats = [
        (counts["opened"], "pull requests opened"),
        (counts["in_review"], "waiting on maintainers"),
        (counts["closed"], "closed without a merge"),
        (counts["repos"], "repositories"),
    ]
    rows = []
    sy = 262
    for value, label in stats:
        rows.append(
            f"""
    <text x="62" y="{sy}" font-family="{MONO}" font-size="21" font-weight="600" fill="{INK}">{value}</text>
    <text x="302" y="{sy}" text-anchor="end" font-family="{MONO}" font-size="11.5"
          fill="{MUTED}">{escape(label)}</text>"""
        )
        sy += 31

    # the field: every pull request ever opened, in creation order
    left, right, cell = 32, 968, 20
    gap = (right - left - len(field) * cell) / max(len(field) - 1, 1)
    cells, landed = [], 0
    for i, state in enumerate(field):
        x = left + i * (cell + gap)
        if state == "merged":
            delay = f' style="animation-delay:{landed * 0.8:.1f}s"' if landed else ""
            cells.append(
                f'<rect class="lit" x="{x:.1f}" y="{452 + extra}" width="{cell}" height="{cell}" rx="3" '
                f'fill="{CYAN}" stroke="#8bf3ff" stroke-width="0.8"{delay}/>'
            )
            landed += 1
        elif state == "open":
            cells.append(
                f'<rect x="{x:.1f}" y="{452 + extra}" width="{cell}" height="{cell}" rx="3" '
                f'fill="#131c25" stroke="#26343f" stroke-width="1"/>'
            )
        else:
            cells.append(
                f'<rect x="{x:.1f}" y="{452 + extra}" width="{cell}" height="{cell}" rx="3" '
                f'fill="#0e151c" stroke="#2b1c22" stroke-width="1"/>'
            )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="{height}" viewBox="0 0 1000 {height}"
     role="img" aria-labelledby="ledgerTitle ledgerDesc">
  <title id="ledgerTitle">The ledger: pull requests merged upstream</title>
  <desc id="ledgerDesc">{len(prs)} merged pull requests in {counts['repos']} repositories,
    {counts['opened']} opened in total, {counts['in_review']} waiting on maintainers.</desc>

  <defs>
    <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0" stop-color="#0b1118"/>
      <stop offset="1" stop-color="#070a0e"/>
    </linearGradient>
    <linearGradient id="figures" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0" stop-color="#7ff0ff"/>
      <stop offset="0.55" stop-color="{CYAN}"/>
      <stop offset="1" stop-color="#0ea5b7"/>
    </linearGradient>
    <radialGradient id="halo" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0" stop-color="{CYAN}" stop-opacity="0.22"/>
      <stop offset="1" stop-color="{CYAN}" stop-opacity="0"/>
    </radialGradient>
    <pattern id="mesh" width="34" height="34" patternUnits="userSpaceOnUse">
      <path d="M34 0H0V34" fill="none" stroke="#131e28" stroke-width="1"/>
    </pattern>
    <style>
      @keyframes breathe {{ 0%,100% {{ opacity:.45 }} 50% {{ opacity:.85 }} }}
      @keyframes blink {{ 0%,48% {{ opacity:1 }} 49%,100% {{ opacity:0 }} }}
      @keyframes land {{ 0%,100% {{ opacity:.6 }} 50% {{ opacity:1 }} }}
      .halo {{ animation: breathe 6s ease-in-out infinite; }}
      .caret {{ animation: blink 1.1s steps(1) infinite; }}
      .lit {{ animation: land 3.6s ease-in-out infinite; }}
      @media (prefers-reduced-motion: reduce) {{ .halo, .caret, .lit {{ animation: none }} }}
    </style>
  </defs>

  <rect width="1000" height="{height}" fill="url(#sky)"/>
  <rect width="1000" height="{height}" fill="url(#mesh)" opacity="0.55"/>
  <ellipse class="halo" cx="182" cy="180" rx="230" ry="150" fill="url(#halo)"/>

  <g font-family="{MONO}">
    <rect x="32" y="22" width="6" height="6" fill="{CYAN}"/>
    <text x="48" y="30" font-size="11.5" letter-spacing="3.4" fill="{MUTED}">REST IN BIT</text>
    <text x="226" y="30" font-size="11.5" letter-spacing="1.6" fill="{DIM}">/ MERGED UPSTREAM</text>
    <rect class="caret" x="956" y="20" width="8" height="12" fill="{CYAN}" opacity="0.8"/>
    <text x="946" y="30" text-anchor="end" font-size="11.5" letter-spacing="1.6"
          fill="{DIM}">AS OF {as_of}</text>
    <path d="M32 46H968" stroke="{LINE}" stroke-width="1"/>
  </g>

  <rect x="32" y="62" width="300" height="{359 + extra}" rx="14" fill="{PANEL}" stroke="{LINE}"/>
  <text x="182" y="172" text-anchor="middle" font-family="{MONO}" font-size="108"
        font-weight="700" fill="url(#figures)">{len(prs):02d}</text>
  <text x="182" y="210" text-anchor="middle" font-family="{MONO}" font-size="10.5"
        letter-spacing="3.6" fill="{MUTED}">MERGED UPSTREAM</text>
  <path d="M62 232H302" stroke="{LINE}" stroke-width="1"/>
  <g font-family="{MONO}">{''.join(rows)}
  </g>
  <text x="182" y="{402 + extra}" text-anchor="middle" font-family="{MONO}" font-size="10.5"
        fill="{DIM}">first merge {first}</text>
{''.join(tiles)}

  <g font-family="{MONO}" font-size="10" letter-spacing="2.8" fill="{DIM}">
    <text x="32" y="{440 + extra}">EVERY PULL REQUEST, IN ORDER</text>
    <text x="968" y="{440 + extra}" text-anchor="end">{counts['opened']} OPENED / {len(prs)} LANDED</text>
  </g>
{''.join(cells)}

  <g font-family="{MONO}" font-size="11.5">
    <path d="M32 {486 + extra}H968" stroke="{LINE}" stroke-width="1"/>
    <text x="32" y="{506 + extra}" fill="{MUTED}"><tspan fill="{GREEN}">+{added}</tspan><tspan
      fill="{DIM}"> insertions  </tspan><tspan fill="{RED}">\u2212{removed}</tspan><tspan
      fill="{DIM}"> deletions  {files} files</tspan></text>
    <text x="968" y="{506 + extra}" text-anchor="end" fill="{DIM}">merged by {escape(merged_by)}</text>
  </g>
</svg>
"""


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print(f"wrote {OUT.relative_to(ROOT)}")
