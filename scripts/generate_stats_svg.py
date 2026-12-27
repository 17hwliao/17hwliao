#!/usr/bin/env python3
"""Generate static GitHub Stats & Top Languages SVGs (dark & light themes).

Zero third-party dependencies — uses only the Python standard library so it can
run locally or inside GitHub Actions without installing extra packages.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

GRAPHQL_ENDPOINT = "https://api.github.com/graphql"

USER_STATS_QUERY = """
query($login: String!, $cursor: String) {
  user(login: $login) {
    name
    login
    followers {
      totalCount
    }
    repositories(
      first: 100
      after: $cursor
      ownerAffiliations: OWNER
      isFork: false
      orderBy: { field: STARGAZERS, direction: DESC }
    ) {
      pageInfo {
        hasNextPage
        endCursor
      }
      nodes {
        name
        stargazerCount
        languages(first: 10, orderBy: { field: SIZE, direction: DESC }) {
          edges {
            size
            node {
              name
              color
            }
          }
        }
      }
    }
    contributionsCollection {
      totalCommitContributions
      restrictedContributionsCount
    }
    pullRequests(first: 1) {
      totalCount
    }
    issues(first: 1) {
      totalCount
    }
    repositoriesContributedTo(
      first: 1
      contributionTypes: [COMMIT, ISSUE, PULL_REQUEST, REPOSITORY]
    ) {
      totalCount
    }
  }
}
"""

THEMES: dict[str, dict[str, str]] = {
    "dark": {
        "bg": "#080b11",
        "grid": "#a4bbcf",
        "grid_opacity": "0.06",
        "title": "#f0f6fc",
        "text": "#e6edf3",
        "muted": "#8b949e",
        "icon": "#94a3b8",
        "accent_start": "#e2e8f0",
        "accent_end": "#94a3b8",
        "ring_track": "#21262d",
        "bar_track": "#161b22",
        "border": "#30363d",
    },
    "light": {
        "bg": "#ffffff",
        "grid": "#647789",
        "grid_opacity": "0.07",
        "title": "#1f2328",
        "text": "#1f2328",
        "muted": "#57606a",
        "icon": "#475569",
        "accent_start": "#1f2328",
        "accent_end": "#64748b",
        "ring_track": "#e5e7eb",
        "bar_track": "#eaeef2",
        "border": "#d0d7de",
    },
}

# Standard 16x16 Octicon path data for crisp, self-contained rendering
ICONS = {
    "star": (
        "M8 .25a.75.75 0 0 1 .673.418l1.882 3.815 4.21.612a.75.75 0 0 1 "
        ".416 1.279l-3.046 2.97.719 4.192a.751.751 0 0 1-1.088.791L8 12.347l"
        "-3.766 1.98a.75.75 0 0 1-1.088-.79l.72-4.194L.818 6.374a.75.75 0 0 1 "
        ".416-1.28l4.21-.611L7.327.668A.75.75 0 0 1 8 .25Zm0 2.445L6.615 "
        "5.5a.75.75 0 0 1-.564.41l-3.097.45 2.24 2.184a.75.75 0 0 1 .216.664"
        "l-.528 3.084 2.769-1.456a.75.75 0 0 1 .698 0l2.77 1.456-.53-3.084"
        "a.75.75 0 0 1 .216-.664l2.24-2.183-3.096-.45a.75.75 0 0 1-.564-.41L8 2.694Z"
    ),
    "commit": (
        "M11.93 8.5a4.002 4.002 0 0 1-7.86 0H.75a.75.75 0 0 1 0-1.5h3.32a4.002 "
        "4.002 0 0 1 7.86 0h3.32a.75.75 0 0 1 0 1.5Zm-1.43-.75a2.5 2.5 0 1 0-5 "
        "0 2.5 2.5 0 0 0 5 0Z"
    ),
    "pr": (
        "M1.5 3.25a2.25 2.25 0 1 1 3 2.122v5.256a2.251 2.251 0 1 1-1.5 0V5.372"
        "A2.25 2.25 0 0 1 1.5 3.25Zm5.677-.177L9.573.677A.25.25 0 0 1 10 .854V2.5"
        "h1A2.5 2.5 0 0 1 13.5 5v5.628a2.251 2.251 0 1 1-1.5 0V5a1 1 0 0 0-1-1h-1"
        "v1.646a.25.25 0 0 1-.427.177L7.177 3.427a.25.25 0 0 1 0-.354ZM3.75 2.5"
        "a.75.75 0 1 0 0 1.5.75.75 0 0 0 0-1.5Zm0 9.5a.75.75 0 1 0 0 1.5.75.75 0 "
        "0 0 0-1.5Zm8.25.75a.75.75 0 1 0 1.5 0 .75.75 0 0 0-1.5 0Z"
    ),
    "issue": (
        "M8 9.5a1.5 1.5 0 1 0 0-3 1.5 1.5 0 0 0 0 3Z M8 0a8 8 0 1 1 0 16A8 8 0 "
        "0 1 8 0ZM1.5 8a6.5 6.5 0 1 0 13 0 6.5 6.5 0 0 0-13 0Z"
    ),
    "repo": (
        "M2 2.5A2.5 2.5 0 0 1 4.5 0h8.75a.75.75 0 0 1 .75.75v12.5a.75.75 0 0 1"
        "-.75.75h-2.5a.75.75 0 0 1 0-1.5h1.75v-2h-8a1 1 0 0 0-.714 1.7.75.75 0 "
        "1 1-1.072 1.05A2.495 2.495 0 0 1 2 11.5Zm10.5-1h-8a1 1 0 0 0-1 1v6.708"
        "A2.486 2.486 0 0 1 4.5 9h8ZM5 12.25a.25.25 0 0 1 .25-.25h3.5a.25.25 0 "
        "0 1 .25.25v3.25a.25.25 0 0 1-.4.2l-1.45-1.087a.249.249 0 0 0-.3 0L5.4 "
        "15.7a.25.25 0 0 1-.4-.2Z"
    ),
}


def resolve_token() -> str:
    for env_key in ("STATS_TOKEN", "METRICS_TOKEN", "GITHUB_TOKEN"):
        value = os.environ.get(env_key, "").strip()
        if value:
            return value
    try:
        proc = subprocess.run(
            ["gh", "auth", "token"],
            capture_output=True,
            text=True,
            check=True,
            timeout=10,
        )
        token = proc.stdout.strip()
        if token:
            return token
    except (FileNotFoundError, subprocess.SubprocessError):
        pass
    raise RuntimeError(
        "No GitHub token found. Set GITHUB_TOKEN / STATS_TOKEN or log in with `gh auth login`."
    )


def graphql_request(token: str, query: str, variables: dict[str, Any]) -> dict[str, Any]:
    payload = json.dumps({"query": query, "variables": variables}).encode("utf-8")
    req = urllib.request.Request(
        GRAPHQL_ENDPOINT,
        data=payload,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "17hwliao-static-stats-generator",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"GitHub GraphQL HTTP {exc.code}: {body[:400]}") from exc
    if data.get("errors"):
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    return data["data"]


def fetch_github_stats(
    username: str, token: str, exclude_repos: set[str], langs_count: int
) -> dict[str, Any]:
    cursor: str | None = None
    repos: list[dict[str, Any]] = []
    user_meta: dict[str, Any] = {}

    while True:
        data = graphql_request(
            token, USER_STATS_QUERY, {"login": username, "cursor": cursor}
        )
        user = data.get("user")
        if not user:
            raise RuntimeError(f"GitHub user '{username}' not found.")
        if not user_meta:
            user_meta = user

        repo_conn = user["repositories"]
        repos.extend(repo_conn.get("nodes") or [])
        page_info = repo_conn.get("pageInfo") or {}
        if not page_info.get("hasNextPage"):
            break
        cursor = page_info.get("endCursor")

    total_stars = sum(int(r.get("stargazerCount") or 0) for r in repos)
    contrib = user_meta["contributionsCollection"]
    total_commits = int(contrib.get("totalCommitContributions") or 0) + int(
        contrib.get("restrictedContributionsCount") or 0
    )
    total_prs = int(user_meta["pullRequests"]["totalCount"])
    total_issues = int(user_meta["issues"]["totalCount"])
    contributed_to = int(user_meta["repositoriesContributedTo"]["totalCount"])
    followers = int(user_meta["followers"]["totalCount"])

    lang_totals: dict[str, dict[str, Any]] = {}
    excluded_lower = {name.lower() for name in exclude_repos}
    for repo in repos:
        repo_name = str(repo.get("name") or "")
        if repo_name.lower() in excluded_lower:
            continue
        for edge in (repo.get("languages") or {}).get("edges") or []:
            node = edge.get("node") or {}
            lang_name = node.get("name")
            size = int(edge.get("size") or 0)
            if not lang_name or size <= 0:
                continue
            color = node.get("color") or "#858585"
            if lang_name not in lang_totals:
                lang_totals[lang_name] = {"name": lang_name, "color": color, "size": 0}
            lang_totals[lang_name]["size"] += size

    sorted_langs = sorted(
        lang_totals.values(), key=lambda item: item["size"], reverse=True
    )[:langs_count]
    top_total_bytes = sum(item["size"] for item in sorted_langs) or 1
    for item in sorted_langs:
        item["percent"] = (item["size"] / top_total_bytes) * 100.0

    rank_level, rank_percentile = calculate_rank(
        commits=total_commits,
        prs=total_prs,
        issues=total_issues,
        stars=total_stars,
        followers=followers,
    )

    return {
        "login": user_meta.get("login") or username,
        "display_name": user_meta.get("name") or username,
        "stars": total_stars,
        "commits": total_commits,
        "prs": total_prs,
        "issues": total_issues,
        "contributed_to": contributed_to,
        "followers": followers,
        "rank_level": rank_level,
        "rank_percentile": rank_percentile,
        "languages": sorted_langs,
    }


def _exponential_cdf(x: float) -> float:
    return 1.0 - math.pow(2.0, -x)


def _log_normal_cdf(x: float) -> float:
    return x / (1.0 + x)


def calculate_rank(
    *, commits: int, prs: int, issues: int, stars: int, followers: int
) -> tuple[str, float]:
    """Match github-readme-stats rank curve for familiar grade display."""
    commits_w, commits_m = 2.0, 250.0
    prs_w, prs_m = 3.0, 50.0
    issues_w, issues_m = 1.0, 25.0
    stars_w, stars_m = 4.0, 50.0
    followers_w, followers_m = 1.0, 10.0

    total_weight = commits_w + prs_w + issues_w + stars_w + followers_w
    weighted_sum = (
        commits_w * _exponential_cdf(commits / commits_m)
        + prs_w * _exponential_cdf(prs / prs_m)
        + issues_w * _exponential_cdf(issues / issues_m)
        + stars_w * _log_normal_cdf(stars / stars_m)
        + followers_w * _log_normal_cdf(followers / followers_m)
    )
    rank = 1.0 - (weighted_sum / total_weight)
    percentile = max(0.0, min(100.0, rank * 100.0))

    thresholds = [
        (1.0, "S"),
        (12.5, "A+"),
        (25.0, "A"),
        (37.5, "A-"),
        (50.0, "B+"),
        (62.5, "B"),
        (75.0, "B-"),
        (87.5, "C+"),
        (100.0, "C"),
    ]
    level = "C"
    for cutoff, label in thresholds:
        if percentile <= cutoff:
            level = label
            break
    return level, percentile


def format_number(value: int) -> str:
    if value >= 1_000_000:
        return f"{value / 1_000_000:.1f}m"
    if value >= 10_000:
        return f"{value / 1_000:.1f}k"
    return f"{value:,}"


def render_stats_svg(stats: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    width, height = 440, 195
    title_text = escape(f"{stats['login']}'s GitHub Stats")

    rows = [
        ("star", "Total Stars Earned:", format_number(stats["stars"])),
        ("commit", "Total Commits (Last Year):", format_number(stats["commits"])),
        ("pr", "Total PRs:", format_number(stats["prs"])),
        ("issue", "Total Issues:", format_number(stats["issues"])),
        ("repo", "Contributed to (last year):", format_number(stats["contributed_to"])),
    ]

    row_markup: list[str] = []
    start_y = 64
    row_step = 26
    for idx, (icon_key, label, value) in enumerate(rows):
        y = start_y + idx * row_step
        row_markup.append(
            f'    <g transform="translate(24, {y - 12})">\n'
            f'      <path d="{ICONS[icon_key]}" fill="{t["icon"]}" transform="scale(0.88)" />\n'
            f"    </g>\n"
            f'    <text x="46" y="{y}" class="label" fill="{t["muted"]}">{escape(label)}</text>\n'
            f'    <text x="276" y="{y}" text-anchor="end" class="value mono" fill="{t["text"]}">{escape(value)}</text>'
        )

    # Progress ring on the right side
    radius = 38.0
    circumference = 2.0 * math.pi * radius
    progress = max(0.18, min(0.95, 1.0 - (stats["rank_percentile"] / 100.0)))
    dash_offset = circumference * (1.0 - progress)
    rank_label = escape(stats["rank_level"])
    top_pct = max(1, min(99, round(stats["rank_percentile"])))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title desc">
  <title id="title">{title_text}</title>
  <desc id="desc">Stars {stats['stars']}, Commits {stats['commits']}, PRs {stats['prs']}, Issues {stats['issues']}, Contributed to {stats['contributed_to']}</desc>
  <defs>
    <clipPath id="clip-{theme_name}">
      <rect width="{width}" height="{height}" rx="10" />
    </clipPath>
    <pattern id="grid-{theme_name}" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M0 24V0H24" fill="none" stroke="{t['grid']}" stroke-opacity="{t['grid_opacity']}" />
    </pattern>
    <linearGradient id="ring-{theme_name}" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{t['accent_start']}" />
      <stop offset="100%" stop-color="{t['accent_end']}" />
    </linearGradient>
  </defs>
  <style>
    .sans {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Consolas, monospace; }}
    .title {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif; font-size: 16px; font-weight: 600; }}
    .label {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 500; }}
    .value {{ font-size: 13.5px; font-weight: 600; }}
    .rank-text {{ font-size: 24px; font-weight: 700; }}
    .rank-sub {{ font-size: 10px; font-weight: 500; letter-spacing: 0.6px; }}
  </style>
  <g clip-path="url(#clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="{t['bg']}" />
    <rect width="{width}" height="{height}" fill="url(#grid-{theme_name})" />

    <text x="24" y="34" class="title" fill="{t['title']}">{title_text}</text>
    <line x1="24" y1="44" x2="{width - 24}" y2="44" stroke="{t['border']}" stroke-opacity="0.65" />

{chr(10).join(row_markup)}

    <!-- Rank ring -->
    <g transform="translate(358, 114)">
      <circle cx="0" cy="0" r="{radius:.0f}" fill="none" stroke="{t['ring_track']}" stroke-width="6.5" />
      <circle cx="0" cy="0" r="{radius:.0f}" fill="none" stroke="url(#ring-{theme_name})" stroke-width="6.5"
              stroke-linecap="round" stroke-dasharray="{circumference:.2f}" stroke-dashoffset="{dash_offset:.2f}"
              transform="rotate(-90)" />
      <text x="0" y="7" text-anchor="middle" class="rank-text sans" fill="{t['title']}">{rank_label}</text>
      <text x="0" y="57" text-anchor="middle" class="rank-sub mono" fill="{t['muted']}">TOP {top_pct}%</text>
    </g>
  </g>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" fill="none" stroke="{t['border']}" />
</svg>
"""


def render_top_langs_svg(stats: dict[str, Any], theme_name: str) -> str:
    t = THEMES[theme_name]
    width, height = 440, 195
    bar_x, bar_y, bar_w, bar_h = 24.0, 56.0, 392.0, 9.0
    langs: list[dict[str, Any]] = stats["languages"]

    segments: list[str] = []
    cur_x = bar_x
    for idx, lang in enumerate(langs):
        seg_w = (
            (bar_x + bar_w - cur_x)
            if idx == len(langs) - 1
            else (bar_w * lang["percent"] / 100.0)
        )
        if seg_w < 0.8 and idx < len(langs) - 1:
            seg_w = 0.8
        color = escape(str(lang["color"]))
        segments.append(
            f'      <rect x="{cur_x:.2f}" y="{bar_y:.1f}" width="{max(0.0, seg_w):.2f}" height="{bar_h:.1f}" fill="{color}" />'
        )
        cur_x += seg_w

    legend_items: list[str] = []
    col_x = [24, 228]
    col_val_x = [204, 416]
    start_y = 92
    row_step = 26

    for idx, lang in enumerate(langs[:8]):
        col = idx % 2
        row = idx // 2
        x = col_x[col]
        val_x = col_val_x[col]
        y = start_y + row * row_step
        name = escape(str(lang["name"]))
        color = escape(str(lang["color"]))
        pct = f"{lang['percent']:.2f}%"
        legend_items.append(
            f'    <circle cx="{x + 5}" cy="{y - 4}" r="4.5" fill="{color}" />\n'
            f'    <text x="{x + 17}" y="{y}" class="lang-name" fill="{t["text"]}">{name}</text>\n'
            f'    <text x="{val_x}" y="{y}" text-anchor="end" class="lang-pct mono" fill="{t["muted"]}">{pct}</text>'
        )

    lang_summary = ", ".join(f"{item['name']} {item['percent']:.1f}%" for item in langs)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" role="img" aria-labelledby="title desc">
  <title id="title">Most Used Languages</title>
  <desc id="desc">{escape(lang_summary)}</desc>
  <defs>
    <clipPath id="clip-{theme_name}">
      <rect width="{width}" height="{height}" rx="10" />
    </clipPath>
    <clipPath id="bar-clip-{theme_name}">
      <rect x="{bar_x:.0f}" y="{bar_y:.0f}" width="{bar_w:.0f}" height="{bar_h:.0f}" rx="4.5" />
    </clipPath>
    <pattern id="grid-{theme_name}" width="24" height="24" patternUnits="userSpaceOnUse">
      <path d="M0 24V0H24" fill="none" stroke="{t['grid']}" stroke-opacity="{t['grid_opacity']}" />
    </pattern>
  </defs>
  <style>
    .mono {{ font-family: 'JetBrains Mono', 'Fira Code', ui-monospace, SFMono-Regular, Consolas, monospace; }}
    .title {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif; font-size: 16px; font-weight: 600; }}
    .lang-name {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Helvetica, Arial, sans-serif; font-size: 13px; font-weight: 500; }}
    .lang-pct {{ font-size: 12px; font-weight: 500; }}
  </style>
  <g clip-path="url(#clip-{theme_name})">
    <rect width="{width}" height="{height}" fill="{t['bg']}" />
    <rect width="{width}" height="{height}" fill="url(#grid-{theme_name})" />

    <text x="24" y="34" class="title" fill="{t['title']}">Most Used Languages</text>
    <line x1="24" y1="44" x2="{width - 24}" y2="44" stroke="{t['border']}" stroke-opacity="0.65" />

    <rect x="{bar_x:.0f}" y="{bar_y:.0f}" width="{bar_w:.0f}" height="{bar_h:.0f}" rx="4.5" fill="{t['bar_track']}" />
    <g clip-path="url(#bar-clip-{theme_name})">
{chr(10).join(segments)}
    </g>

{chr(10).join(legend_items)}
  </g>
  <rect x="0.5" y="0.5" width="{width - 1}" height="{height - 1}" rx="10" fill="none" stroke="{t['border']}" />
</svg>
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate static GitHub stats SVGs.")
    parser.add_argument("--username", default="17hwliao")
    parser.add_argument("--out-dir", default="assets")
    parser.add_argument(
        "--exclude-repo",
        action="append",
        default=[],
        help="Repository name to exclude from Top Languages (can repeat).",
    )
    parser.add_argument("--langs-count", type=int, default=8)
    args = parser.parse_args()

    exclude_repos = set(args.exclude_repo) if args.exclude_repo else {"17hwliao.github.io"}
    token = resolve_token()
    stats = fetch_github_stats(args.username, token, exclude_repos, args.langs_count)

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    outputs = {
        "stats-dark.svg": render_stats_svg(stats, "dark"),
        "stats-light.svg": render_stats_svg(stats, "light"),
        "top-langs-dark.svg": render_top_langs_svg(stats, "dark"),
        "top-langs-light.svg": render_top_langs_svg(stats, "light"),
    }
    for filename, content in outputs.items():
        (out_dir / filename).write_text(content, encoding="utf-8", newline="\n")

    print(
        f"Generated 4 static SVGs in {out_dir}: "
        f"stars={stats['stars']}, commits={stats['commits']}, prs={stats['prs']}, "
        f"issues={stats['issues']}, contributed_to={stats['contributed_to']}, "
        f"rank={stats['rank_level']} (top {stats['rank_percentile']:.1f}%)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
