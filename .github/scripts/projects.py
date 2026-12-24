import json
import os
import re
import sys
from datetime import date
from html import escape
from http.client import HTTPException
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen

from project_card import render


ROOT = Path(__file__).resolve().parents[2]
ASSETS = "https://raw.githubusercontent.com/0xprasanth/0xprasanth/output"
START = "<!-- featured-projects -->"
END = "<!-- /featured-projects -->"


def load_projects(path):
    projects = json.loads(path.read_text(encoding="utf-8"))
    ids = set()
    for project in projects:
        slug = project["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in ids:
            raise ValueError(f"Invalid or duplicate project id: {slug}")
        ids.add(slug)
        if not re.fullmatch(r"[\w.-]+/[\w.-]+", project["repo"]):
            raise ValueError(f"Expected owner/repo for {slug}")
        if "website" in project and not project["website"].startswith("https://"):
            raise ValueError(f"Expected an HTTPS website for {slug}")
    if not projects:
        raise ValueError("Expected at least one featured project")
    return projects


def fetch(url, extract):
    request = Request(url)
    token = os.environ.get("GH_TOKEN")
    if request.host == "api.github.com" and token:
        request.add_unredirected_header("Authorization", f"Bearer {token}")
    try:
        with urlopen(request, timeout=8) as response:
            return extract(json.load(response))
    except (OSError, HTTPException, ValueError, KeyError, IndexError, TypeError) as error:
        if not isinstance(error, HTTPError) or error.code != 404:
            print(f"Skipping optional project data for {url}: {error}", file=sys.stderr)
        return None


def updated(value):
    return f"Updated {date.fromisoformat(value[:10]):%b %d, %Y}"


def stats_for(project):
    repo = f'https://api.github.com/repos/{project["repo"]}'
    stats = []
    if "npm" in project:
        package = quote(project["npm"], safe="@/")
        version = fetch(f"https://registry.npmjs.org/{package}/latest", lambda d: d["version"])
        count = fetch(f"https://api.npmjs.org/downloads/point/last-month/{package}",
                      lambda d: int(d["downloads"]))
        if version:
            stats.append(f"npm v{version}")
        if count is not None:
            unit = "download" if count == 1 else "downloads"
            stats.append(f"{count:,} {unit}/mo")
        if stats:
            return stats
    if "path" in project:
        query = urlencode({"path": project["path"], "per_page": 1})
        last = fetch(f"{repo}/commits?{query}", lambda d: updated(d[0]["commit"]["committer"]["date"]))
        return [last] if last else []

    release = fetch(f"{repo}/releases/latest", lambda d: d["tag_name"])
    if release:
        stats.append(str(release))
    metrics = fetch(repo, lambda d: (int(d["stargazers_count"]), int(d["forks_count"]),
                                     updated(d["pushed_at"])))
    if metrics:
        stars, forks, last = metrics
        for count, label in [(stars, "star"), (forks, "fork")]:
            if count:
                stats.append(f"{count:,} {label}" + ("" if count == 1 else "s"))
        if not stars and not forks:
            stats.append(last)
    return stats


def readme_block(projects):
    cards, links = [], []
    for project in projects:
        name = escape(project["name"])
        url = "https://github.com/" + project["repo"]
        if "path" in project:
            url += "/tree/main/" + quote(project["path"])
        asset = f'{ASSETS}/project-{project["id"]}'
        alt = f'{name}. {escape(project["description"])} {escape(", ".join(project["stack"]))}.'
        cards.append(f'''  <a href="{url}"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="{asset}-dark.svg">
    <img width="260" alt="{alt}" src="{asset}-light.svg">
  </picture></a>''')
        if "website" in project:
            links.append(f'<a href="{escape(project["website"])}">{name} website</a>')
        if "npm" in project:
            package = quote(project["npm"], safe="@/")
            links.append(f'<a href="https://www.npmjs.com/package/{package}">{name} on npm</a>')

    lines = [START, '<p align="center">', *cards, '</p>']
    if links:
        lines.extend(['', '<p align="center">', '  ' + ' ·\n  '.join(links), '</p>'])
    return "\n".join([*lines, END])


def write_cards(projects, output):
    output.mkdir(parents=True, exist_ok=True)
    for project in projects:
        stats = stats_for(project)
        for theme in ("light", "dark"):
            path = output / f'project-{project["id"]}-{theme}.svg'
            path.write_text(render(project, stats, theme), encoding="utf-8")


if __name__ == "__main__":
    projects = load_projects(ROOT / "projects.json")
    if sys.argv[1:] == ["--update-readme"]:
        path = ROOT / "README.md"
        text = path.read_text(encoding="utf-8")
        start = text.index(START)
        end = text.index(END, start) + len(END)
        path.write_text(text[:start] + readme_block(projects) + text[end:], encoding="utf-8")
    elif len(sys.argv) == 2:
        write_cards(projects, Path(sys.argv[1]))
    else:
        sys.exit("Usage: projects.py OUTPUT_DIRECTORY | --update-readme")
