"""Fetch real GitHub profile, repository, and contribution calendar data.

Uses GitHub GraphQL API with full repository pagination when GITHUB_TOKEN is
available, with a paginated public REST + contribution calendar fallback.
Never accesses or exposes private repository contents, and raises on unparseable
contribution calendars so last-known-good SVGs are never overwritten with zeros.
"""

from __future__ import annotations

import json
import os
import re
import urllib.request
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from typing import Any

USER_AGENT = "Dunnguyn-Profile-Generator/1.1"
DEFAULT_USERNAME = "Dunnguyn"
LANGUAGE_METHOD = "Primary language share across non-fork public repositories"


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


def compute_streaks(
    days: list[dict[str, Any]],
    reference_date: date | None = None,
) -> tuple[int, int, int]:
    """Return (active_days, current_streak, longest_streak) with calendar-gap awareness.

    Missing dates in `days` are treated as 0-contribution gaps and break streaks.
    """
    if not days:
        return 0, 0, 0

    day_counts: dict[date, int] = {}
    for d in days:
        dt = date.fromisoformat(d["date"])
        day_counts[dt] = int(d.get("count", 0))

    sorted_dates = sorted(day_counts.keys())
    active_days = sum(1 for dt in sorted_dates if day_counts[dt] > 0)

    longest = 0
    running = 0
    prev_dt: date | None = None
    for dt in sorted_dates:
        if day_counts[dt] > 0:
            if prev_dt is not None and (dt - prev_dt) == timedelta(days=1):
                running += 1
            else:
                running = 1
            if running > longest:
                longest = running
            prev_dt = dt
        else:
            running = 0
            prev_dt = None

    today = reference_date or datetime.now(timezone.utc).date()
    # Allow streak to start from today, or from yesterday if today has no activity yet
    cursor = today
    if day_counts.get(cursor, 0) == 0 and day_counts.get(cursor - timedelta(days=1), 0) > 0:
        cursor = cursor - timedelta(days=1)

    current = 0
    while day_counts.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)

    return active_days, current, longest


def fetch_via_graphql(username: str, token: str) -> dict[str, Any]:
    """Fetch user stats and contribution calendar via GitHub GraphQL API with pagination."""
    cal_query = """
    query($login: String!) {
      user(login: $login) {
        login
        repositories(privacy: PUBLIC, ownerAffiliations: OWNER) {
          totalCount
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
    repos_query = """
    query($login: String!, $cursor: String) {
      user(login: $login) {
        repositories(privacy: PUBLIC, first: 100, after: $cursor, ownerAffiliations: OWNER) {
          nodes {
            name
            isFork
            stargazerCount
            primaryLanguage { name }
          }
          pageInfo {
            hasNextPage
            endCursor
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
        {"query": cal_query, "variables": {"login": username}},
        token=token,
    )
    if "errors" in res:
        raise RuntimeError(f"GraphQL error: {res['errors']}")

    user = res["data"]["user"]
    if not user:
        raise RuntimeError(f"GitHub user not found: {username}")

    public_repos = int(user["repositories"]["totalCount"])

    # Paginate all public repositories
    repos: list[dict[str, Any]] = []
    cursor: str | None = None
    while True:
        page_res = _http_post_json(
            "https://api.github.com/graphql",
            {"query": repos_query, "variables": {"login": username, "cursor": cursor}},
            token=token,
        )
        if "errors" in page_res:
            raise RuntimeError(f"GraphQL repo pagination error: {page_res['errors']}")
        repo_conn = page_res["data"]["user"]["repositories"]
        repos.extend(repo_conn.get("nodes", []))
        page_info = repo_conn.get("pageInfo", {})
        if not page_info.get("hasNextPage"):
            break
        cursor = page_info.get("endCursor")

    total_stars = sum(int(r.get("stargazerCount", 0)) for r in repos)
    lang_counts: Counter[str] = Counter()
    for r in repos:
        if not r.get("isFork") and r.get("primaryLanguage"):
            lang_counts[r["primaryLanguage"]["name"]] += 1

    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks: list[list[dict[str, Any]]] = []
    flat_days: list[dict[str, Any]] = []
    for w in cal.get("weeks", []):
        week_days = []
        for d in w.get("contributionDays", []):
            item = {
                "date": d["date"],
                "count": int(d["contributionCount"]),
                "level": level_map.get(d["contributionLevel"], 0),
            }
            week_days.append(item)
            flat_days.append(item)
        if week_days:
            weeks.append(week_days)

    if not flat_days:
        raise RuntimeError("GraphQL contribution calendar returned 0 days")

    active_days, current_streak, longest_streak = compute_streaks(flat_days)

    return {
        "username": user["login"],
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "github_graphql",
        "scope_note": f"Public repos & contribution calendar (last 365d) · {LANGUAGE_METHOD}",
        "total_contributions": int(cal["totalContributions"]),
        "active_days": active_days,
        "current_streak": current_streak,
        "longest_streak": longest_streak,
        "public_repos": public_repos,
        "total_stars": total_stars,
        "top_languages": _format_languages(lang_counts),
        "weeks": weeks,
    }


def _parse_public_calendar_html(html: str) -> tuple[int, list[list[dict[str, Any]]], bool]:
    """Parse GitHub's public contributions calendar HTML fragment.

    Returns (total_contributions, weeks, counts_are_estimated).
    Raises RuntimeError if no contribution days can be parsed.
    """
    total_match = re.search(r"([\d,]+)\s+contributions?\s+in\s+the\s+last\s+year", html)
    total_reported = int(total_match.group(1).replace(",", "")) if total_match else 0

    id_date_pattern = re.compile(
        r'id="(contribution-day-component-\d+-\d+)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"'
    )
    tooltip_pattern = re.compile(
        r'for="(contribution-day-component-\d+-\d+)"[^>]*>([^<]+)</tool-tip>'
    )
    cell_pattern = re.compile(
        r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"'
    )

    tooltip_counts: dict[str, int] = {}
    for cid, text in tooltip_pattern.findall(html):
        m = re.search(r"(\d+)\s+contribution", text)
        tooltip_counts[cid] = int(m.group(1)) if m else 0

    day_map: dict[str, dict[str, Any]] = {}
    counts_estimated = False

    id_matches = id_date_pattern.findall(html)
    if id_matches and tooltip_counts:
        for cid, d_str, lvl in id_matches:
            lvl_int = int(lvl)
            if cid in tooltip_counts:
                cnt = tooltip_counts[cid]
            else:
                cnt = 1 if lvl_int > 0 else 0
                counts_estimated = True
            day_map[d_str] = {"date": d_str, "count": cnt, "level": lvl_int}
    else:
        for d_str, lvl in cell_pattern.findall(html):
            lvl_int = int(lvl)
            # Without tooltips, only presence (>0) is known, not exact daily count
            day_map[d_str] = {"date": d_str, "count": 1 if lvl_int > 0 else 0, "level": lvl_int}
            counts_estimated = True

    if not day_map:
        raise RuntimeError("Could not parse any contribution days from public calendar HTML")

    sorted_days = sorted(day_map.values(), key=lambda x: x["date"])
    if not total_reported:
        if counts_estimated:
            raise RuntimeError("Could not determine total contributions from public calendar HTML")
        total_reported = sum(d["count"] for d in sorted_days)

    weeks: list[list[dict[str, Any]]] = []
    current_week: list[dict[str, Any]] = []
    for d in sorted_days:
        dt = date.fromisoformat(d["date"])
        if dt.weekday() == 6 and current_week:
            weeks.append(current_week)
            current_week = []
        current_week.append(d)
    if current_week:
        weeks.append(current_week)

    return total_reported, weeks, counts_estimated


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
    """Fallback fetcher using paginated unauthenticated GitHub REST API + public calendar."""
    user = json.loads(_http_get(f"https://api.github.com/users/{username}"))

    repos: list[dict[str, Any]] = []
    page = 1
    while True:
        batch = json.loads(
            _http_get(f"https://api.github.com/users/{username}/repos?per_page=100&page={page}&sort=updated")
        )
        if not batch:
            break
        repos.extend(batch)
        if len(batch) < 100:
            break
        page += 1

    total_stars = sum(int(r.get("stargazers_count", 0)) for r in repos)
    lang_counts: Counter[str] = Counter()
    for r in repos:
        if not r.get("fork") and r.get("language"):
            lang_counts[r["language"]] += 1

    cal_html = _http_get(f"https://github.com/users/{username}/contributions")
    total_contribs, weeks, counts_estimated = _parse_public_calendar_html(cal_html)
    flat_days = [d for w in weeks for d in w]
    active_days, current_streak, longest_streak = compute_streaks(flat_days)

    scope_suffix = " (daily counts estimated from activity levels)" if counts_estimated else ""
    return {
        "username": user.get("login", username),
        "fetched_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "source": "github_public_rest",
        "scope_note": f"Public repos & contribution calendar (last 365d){scope_suffix} · {LANGUAGE_METHOD}",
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
            pass
    return fetch_via_public_api(username)


if __name__ == "__main__":
    data = fetch_github_data()
    summary = {k: v for k, v in data.items() if k != "weeks"}
    summary["weeks_count"] = len(data.get("weeks", []))
    print(json.dumps(summary, indent=2))
