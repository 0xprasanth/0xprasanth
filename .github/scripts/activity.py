"""Collect a GitHub profile and render the README dashboard. Python 3.9+."""

import base64
import json
import subprocess
import sys
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

from dashboard import render


GOAL_DAYS = 52

QUERY = """
query($login: String!, $from: DateTime!, $to: DateTime!, $after: String) {
  user(login: $login) {
    login name createdAt websiteUrl avatarUrl(size: 128)
    socialAccounts(first: 10) { nodes { provider url } }
    pullRequests { totalCount }
    issues { totalCount }
    contributionsCollection(from: $from, to: $to) {
      totalCommitContributions
      totalRepositoriesWithContributedCommits
      contributionCalendar {
        weeks { contributionDays { date contributionCount } }
      }
    }
    repositories(first: 100, after: $after, privacy: PUBLIC,
                 ownerAffiliations: OWNER, isFork: false) {
      pageInfo { hasNextPage endCursor }
      nodes {
        stargazerCount
        languages(first: 20, orderBy: {field: SIZE, direction: DESC}) {
          totalSize
          edges { size node { name } }
        }
      }
    }
  }
}
"""


def fetch(login, now):
    start = (now.date() - timedelta(days=364)).isoformat() + "T00:00:00Z"
    args = ["gh", "api", "graphql", "-f", "query=" + QUERY, "-f", "login=" + login,
            "-f", "from=" + start, "-f", "to=" + now.strftime("%Y-%m-%dT%H:%M:%SZ")]
    pagination = []
    repos = []
    while True:
        result = json.loads(subprocess.check_output(args + pagination))
        if result.get("errors"):
            raise ValueError(result["errors"])
        user = result["data"]["user"]
        page = user["repositories"]
        repos.extend(page["nodes"])
        info = page["pageInfo"]
        if not info["hasNextPage"]:
            return user, repos
        pagination = ["-f", "after=" + info["endCursor"]]


def summarize(user, repos, today):
    activity = user["contributionsCollection"]
    weeks = activity["contributionCalendar"]["weeks"]
    days = [d for week in weeks for d in week["contributionDays"]]
    expected = [(today - timedelta(days=i)).isoformat() for i in reversed(range(365))]
    days = [d for d in days if expected[0] <= d["date"] <= expected[-1]]
    if [d["date"] for d in days] != expected:
        raise ValueError("Incomplete or out-of-order GitHub calendar")
    counts = [d["contributionCount"] for d in days]
    weekdays = [0] * 7
    streak = longest = 0
    for day, count in zip(days, counts):
        weekdays[date.fromisoformat(day["date"]).weekday()] += count
        if day["date"] == expected[-1] and not count:
            break  # Today is still in progress.
        streak = streak + 1 if count else 0
        longest = max(streak, longest)

    sizes = Counter()
    total_bytes = 0
    for repo in repos:
        languages = repo["languages"]
        total_bytes += languages["totalSize"]
        for edge in languages["edges"]:
            sizes[edge["node"]["name"]] += edge["size"]
    top = dict(sizes.most_common(4))
    if total_bytes > sum(top.values()):
        top["Other"] = total_bytes - sum(top.values())

    active = sum(n > 0 for n in counts)
    score = min(100, active * 100 // GOAL_DAYS)
    grade = next(g for threshold, g in [(90, "A"), (75, "B"), (50, "C"), (25, "D"), (0, "E")]
                 if score >= threshold)
    return {
        "date": today.isoformat(),
        "profile": {
            "login": user["login"], "name": user["name"] or user["login"],
            "joined": user["createdAt"][:10], "website": user["websiteUrl"],
            "avatar": user["avatarUrl"], "social": user["socialAccounts"]["nodes"],
        },
        "stars": sum(r["stargazerCount"] for r in repos),
        "pullRequests": user["pullRequests"]["totalCount"],
        "issues": user["issues"]["totalCount"],
        "commits": activity["totalCommitContributions"],
        "commitRepositories": activity["totalRepositoriesWithContributedCommits"],
        "contributions": sum(counts), "activeDays": active,
        "currentStreak": streak, "longestStreak": longest,
        "consistency": {"score": score, "grade": grade, "goalDays": GOAL_DAYS},
        "languageBytes": top, "weekdayCounts": weekdays, "calendar": dict(zip(expected, counts)),
    }


def avatar(url):
    if not url.startswith("https://avatars.githubusercontent.com/"):
        return None
    try:
        with urlopen(url, timeout=15) as response:
            data = response.read()
    except (OSError, HTTPException):
        return None
    mime = "jpeg" if data.startswith(b"\xff\xd8") else "png" if data.startswith(b"\x89PNG") else None
    if mime:
        return f"data:image/{mime};base64," + base64.b64encode(data).decode()


def write_dashboard(output, stats, photo):
    history = output / "history"
    history.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(stats, indent=2, ensure_ascii=False) + "\n"
    (output / "activity.json").write_text(payload, encoding="utf-8")
    (history / (stats["date"] + ".json")).write_text(payload, encoding="utf-8")
    for theme in ("light", "dark"):
        (output / f"activity-{theme}.svg").write_text(render(stats, photo, theme), encoding="utf-8")


if __name__ == "__main__":
    now = datetime.now(timezone.utc)
    user, repos = fetch(sys.argv[1], now)
    write_dashboard(Path(sys.argv[2]), summarize(user, repos, now.date()), avatar(user["avatarUrl"]))
