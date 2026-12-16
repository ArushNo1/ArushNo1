#!/usr/bin/env python3
"""Regenerate assets/stats.svg from public GitHub data.

Uses the GitHub search API *unauthenticated* on purpose: without a token the
API can only see public repositories, so private activity can never leak into
the card. Any GITHUB_TOKEN in the environment is deliberately ignored.

What the numbers mean (as defined by GitHub search):
  commits  search/commits  author:<user> author-date:<window> merge:false
           Commits whose author email is linked to <user>, on the default
           branch of public, non-fork repositories GitHub has indexed.
           Merge commits are excluded.
  PRs      search/issues   author:<user> type:pr created:<window>
           Pull requests opened by <user> in public repositories, plus the
           subset with is:merged.

Usage:  python3 scripts/gen_stats.py [--user ArushNo1] [--end YYYY-MM-DD] [--days 365]
Stdlib only. Makes 3 search requests (unauthenticated limit is 10/min).
"""
import argparse
import datetime as dt
import json
import pathlib
import time
import urllib.parse
import urllib.request

API = "https://api.github.com"
OUT = pathlib.Path(__file__).resolve().parent.parent / "assets" / "stats.svg"

BG, BORDER, GREEN, AMBER, FG, DIM = "#0e1110", "#2a312d", "#7ee787", "#e3b341", "#e6eae7", "#8b948f"
MONO = "ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace"


def search_count(kind: str, query: str) -> int:
    url = f"{API}/search/{kind}?" + urllib.parse.urlencode({"q": query, "per_page": 1})
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-readme-stats",
    })
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if data.get("incomplete_results"):
        raise SystemExit(f"GitHub returned incomplete results for {query!r}; not writing a partial count")
    return int(data["total_count"])


def render(user, start, end, commits, prs, merged, generated):
    w, h = 400, 172
    x0 = 20
    row = lambda y, label, value, note: (
        f'<text x="{x0}" y="{y}" class="t dim">{label}</text>'
        f'<text x="{x0 + 132}" y="{y}" class="t big" text-anchor="end">{value}</text>'
        f'<text x="{x0 + 148}" y="{y}" class="t">{note}</text>'
    )
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="title desc">
  <title id="title">Public GitHub activity for {user}, {start} to {end}</title>
  <desc id="desc">{commits} non-merge commits and {prs} pull requests opened ({merged} merged) in public repositories. Source: GitHub search API, unauthenticated. Generated {generated}.</desc>
  <style>
    .t {{ font-family: {MONO}; font-size: 13px; fill: {FG}; }}
    .dim {{ fill: {DIM}; }}
    .g {{ fill: {GREEN}; }}
    .a {{ fill: {AMBER}; }}
    .big {{ font-size: 22px; font-weight: 700; fill: {GREEN}; }}
    .s {{ font-size: 12px; }}
  </style>
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}" rx="8" fill="{BG}" stroke="{BORDER}"/>
  <text x="{x0}" y="30" class="t"><tspan class="a">$</tspan> activity <tspan class="dim">--public</tspan> <tspan class="g">{start}..{end}</tspan></text>
  {row(70, "commits", commits, "authored, non-merge")}
  {row(104, "PRs", prs, f"opened, {merged} merged")}
  <text x="{x0}" y="138" class="t s dim">public repos · default branches · no forks</text>
  <text x="{x0}" y="156" class="t s dim">GitHub search API, no token · {generated}</text>
</svg>
'''


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--user", default="ArushNo1")
    p.add_argument("--end", default=dt.datetime.now(dt.timezone.utc).date().isoformat())
    p.add_argument("--days", type=int, default=365)
    a = p.parse_args()

    end = dt.date.fromisoformat(a.end)
    start = end - dt.timedelta(days=a.days - 1)  # inclusive range covering exactly --days days
    win = f"{start}..{end}"

    commits = search_count("commits", f"author:{a.user} author-date:{win} merge:false")
    time.sleep(7)  # stay well under the unauthenticated search limit
    prs = search_count("issues", f"author:{a.user} type:pr created:{win}")
    time.sleep(7)
    merged = search_count("issues", f"author:{a.user} type:pr is:merged created:{win}")

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(a.user, start, end, commits, prs, merged, dt.date.today().isoformat()))
    print(f"window {win}: commits={commits} prs={prs} merged={merged} -> {OUT}")


if __name__ == "__main__":
    main()
