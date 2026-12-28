"""Fetch real GitHub profile, repository, and contribution calendar data.

Uses GitHub GraphQL API when GITHUB_TOKEN is available, with a graceful
public REST + contribution calendar fallback for local execution.
Never accesses or exposes private repository contents.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from collections import Counter
from datetime import date, datetime, timezone
from typing import Any

USER_AGENT = "Dunnguyn-Profile-Generator/1.0"
DEFAULT_USERNAME = "Dunnguyn"


def _http_get(url: str, headers: dict[str, str] | None = None, timeout: int = 20) -> str:
    req_headers = {"User-Agent": USER_AGENT}
    if headers:
        req_headers.update(headers)
    req = urllib.request.Request(url, headers=req_headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8")


def _http_post_json(url: str, payload: dict[str, Any], token: str, timeout: int = 20) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "User-Agent": USER_AGENT,
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def compute_streaks(days: list[dict[str, Any]]) -> tuple[int, int, int]:
    """Return (active_days, current_streak, longest_streak) from sorted daily records."""
    if not days:
        return 0, 0, 0

    sorted_days = sorted(days, key=lambda d: d["date"])
    active_days = sum(1 for d in sorted_days if d["count"] > 0)

    longest = 0
    running = 0
    for d in sorted_days:
        if d["count"] > 0:
            running += 1
            if running > longest:
                longest = running
        else:
            running = 0

    # Current streak: count backwards from today (or yesterday if today has 0 so far)
    today_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    eligible = [d for d in sorted_days if d["date"] <= today_str]
    current = 0
    if eligible:
        idx = len(eligible) - 1
        if eligible[idx]["count"] == 0 and idx > 0 and eligible[idx - 1]["count"] > 0:
            idx -= 1
        while idx >= 0 and eligible[idx]["count"] > 0:
            current += 1
            idx -= 1

    return active_days, current, longest


def fetch_via_graphql(username: str, token: str) -> dict[str, Any]:
    """Fetch user stats and contribution calendar via GitHub GraphQL API."""
    query = """
    query($login: String!) {
      user(login: $login) {
        login
        name
        repositories(privacy: PUBLIC, first: 100, ownerAffiliations: OWNER) {
          totalCount
          nodes {
            name
            isFork
            stargazerCount
            primaryLanguage { name }
          }
        }
        contributionsCollection {
          contributionCalendar {
            totalContributions
            weeks {
              contributionDays {
                date
                contributionCount
                contributionLevel
              }
            }
          }
        }
      }
    }
    """
    level_map = {
        "NONE": 0,
        "FIRST_QUARTILE": 1,
        "SECOND_QUARTILE": 2,
        "THIRD_QUARTILE": 3,
        "FOURTH_QUARTILE": 4,
    }
    res = _http_post_json(
        "https://api.github.com/graphql",
        {"query": query, "variables": {"login": username}},
        token=token,
    )
    if "errors" in res:
        raise RuntimeError(f"GraphQL error: {res['errors']}")

    user = res["data"]["user"]
    repos = user["repositories"]["nodes"]
    public_repos = user["repositories"]["totalCount"]
    total_stars = sum(r.get("stargazerCount", 0) for r in repos)

    lang_counts: Counter[str] = Counter()
    for r in repos:
        if not r.get("isFork") and r.get("primaryLanguage"):
            lang_counts[r["primaryLanguage"]["name"]] += 1

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks: list[list[dict[str, Any]]] = []
    flat_days: list[dict[str, Any]] = []
    for w in cal["weeks"]:
        week_days = []
        for d in w["contributionDays"]:
            item = {
                "date": d["date"],
                "count": int(d["contributionCount"]),
                "level": level_map.get(d["contributionLevel"], 0),
            }
            week_days.append(item)
            flat_days.append(item)
        weeks.append(week_days)

    active_days, current_streak, longest_streak = compute_streaks(flat_days)

    return {
        "username": user["login"],
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "github_graphql",
        "scope_note": "Public repositories & GitHub contribution calendar (last 365 days)",
        "total_contributions": int(cal["totalContributions"]),
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "public_repos": int(public_repos),
        "total_stars": int(total_stars),
        "top_languages": _format_languages(lang_counts),
        "weeks": weeks,
    }


def _parse_public_calendar_html(html: str) -> tuple[int, list[list[dict[str, Any]]]]:
    """Parse GitHub's public contributions calendar HTML fragment."""
    # Match total contributions heading
    total_match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total_reported = int(total_match.group(1).replace(",", "")) if total_match else 0

    # Match td elements with data-date and data-level
    cell_pattern = re.compile(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"'
    )
    # Also try to extract tooltip counts by id if present
    id_date_pattern = re.compile(
        r'id="(contribution-day-component-\d+-\d+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"'
    )
    tooltip_pattern = re.compile(
        r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]+)</tool-tip>'
    )

    tooltip_counts: dict[str, int] = {}
    for cid, text in tooltip_pattern.findall(html):
        m = re.search(r"(\d+)\s+contribution", text)
        tooltip_counts[cid] = int(m.group(1)) if m else 0

    day_map: dict[str, dict[str, Any]] = {}
    for cid, d_str, lvl in id_date_pattern.findall(html):
        lvl_int = int(lvl)
        cnt = tooltip_counts.get(cid, lvl_int)
        day_map[d_str] = {"date": d_str, "count": cnt, "level": lvl_int}

    if not day_map:
        for d_str, lvl in cell_pattern.findall(html):
            lvl_int = int(lvl)
            day_map[d_str] = {"date": d_str, "count": lvl_int, "level": lvl_int}

    sorted_days = sorted(day_map.values(), key=lambda x: x["date"])
    if not total_reported:
        total_reported = sum(d["count"] for d in sorted_days)

    # Group into 7-day weeks starting Sunday
    weeks: list[list[dict[str, Any]]] = []
    current_week: list[dict[str, Any]] = []
    for d in sorted_days:
        dt = date.fromisoformat(d["date"])
        # Python weekday(): Mon=0..Sun=6 -> GitHub starts week on Sun
        if dt.weekday() == 6 and current_week:
            weeks.append(current_week)
            current_week = []
        current_week.append(d)
    if current_week:
        weeks.append(current_week)

    return total_reported, weeks


def _format_languages(lang_counts: Counter[str], limit: int = 5) -> list[dict[str, Any]]:
    total = sum(lang_counts.values())
    if total == 0:
        return []
    result = []
    for name, count in lang_counts.most_common(limit):
        pct = round((count / total) * 100, 1)
        result.append({"name": name, "count": count, "percent": pct})
    return result


def fetch_via_public_api(username: str) -> dict[str, Any]:
    """Fallback fetcher using unauthenticated GitHub REST API + public calendar."""
    user_raw = _http_get(f"https://api.github.com/users/{username}")
    user = json.loads(user_raw)

    repos_raw = _http_get(f"https://api.github.com/users/{username}/repos?per_page=100&sort=updated")
    repos = json.loads(repos_raw)

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    lang_counts: Counter[str] = Counter()
    for r in repos:
        if not r.get("fork") and r.get("language"):
            lang_counts[r["language"]] += 1

    cal_html = _http_get(f"https://github.com/users/{username}/contributions")
    total_contribs, weeks = _parse_public_calendar_html(cal_html)
    flat_days = [d for w in weeks for d in w]
    active_days, current_streak, longest_streak = compute_streaks(flat_days)

    return {
        "username": user.get("login", username),
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "github_public_rest",
        "scope_note": "Public repositories & GitHub contribution calendar (last 365 days)",
        "total_contributions": total_contribs,
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "public_repos": int(user.get("public_repos", len(repos))),
        "total_stars": total_stars,
        "top_languages": _format_languages(lang_counts),
        "weeks": weeks,
    }


def fetch_github_data(username: str = DEFAULT_USERNAME) -> dict[str, Any]:
    """Fetch GitHub data, preferring GraphQL when GITHUB_TOKEN is set."""
    token = os.environ.get("GITHUB_TOKEN", "").strip()
    if token:
        try:
            return fetch_via_graphql(username, token)
        except Exception:
            # Fall back to public REST if token lacks scope or fails transiently
            pass
    return fetch_via_public_api(username)


if __name__ == "__main__":
    data = fetch_github_data()
    summary = {k: v for k, v in data.items() if k != "weeks"}
    summary["weeks_count"] = len(data.get("weeks", []))
    print(json.dumps(summary, indent=2))
