"""Refresh the "More Projects" table in the profile README.

Pulls the public repositories for the profile owner from the GitHub API,
drops the profile repo / forks / lab repos / already-featured projects, and
rewrites everything between the PROJECTS markers in README.md.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

README = Path("README.md")
START = "<!-- PROJECTS:START -->"
END = "<!-- PROJECTS:END -->"
MAX_PROJECTS = 8

# Repos that should not show up in the auto-generated "More Projects" table.
EXCLUDE = {
    "nazeer-ahmed-cs",              # this profile repo
    "week_4",
    "Power_BI_tasks",
    "Web_Engineering_Labs",
    "Machine_Learning_Labs",
    "Lab-Agile-Planning",
    "skills-copilot-codespaces-vscode",
}

# Friendly fallbacks for repos that have no GitHub description set.
FALLBACK_DESCRIPTIONS = {
    "shopkit": "Responsive e-commerce storefront UI built with React, TypeScript, and Vite.",
}

# Manually pinned projects that are not in the public repo list (e.g. private
# repos). These rows are kept on every refresh.
MANUAL_ROWS = [
    "| [Nazeer Ahmed — Portfolio (GitHub Pages)](https://nazeer-ahmed-cs.github.io) "
    "| Original personal portfolio built with HTML, CSS, and JavaScript, hosted on GitHub Pages. "
    "| `HTML` `CSS` `JavaScript` | [Live](https://nazeer-ahmed-cs.github.io) |",
]

# Curated in the "Featured Projects" section, so keep them out of the table.
FEATURED = {
    "Kisan-Saathi",
    "ai-hub",
    "vehicle-speed-detection",
    "resume-analyzer",
    "cinevault-movie-management-system",
    "codenest",
    "roshni",
    "arcade-gaming",
}


def get_owner() -> str:
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if "/" in repo:
        return repo.split("/", 1)[0]
    return "nazeer-ahmed-cs"


def fetch_repos(owner: str) -> list[dict]:
    url = (
        f"https://api.github.com/users/{owner}/repos"
        "?per_page=100&sort=pushed&direction=desc&type=owner"
    )
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{owner}-profile-readme",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"

    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def clean(text: str, limit: int = 110) -> str:
    text = " ".join((text or "").split())
    text = text.replace("|", "\\|")
    if len(text) > limit:
        text = text[: limit - 1].rstrip() + "…"
    return text


def build_table(repos: list[dict]) -> str:
    rows = list(MANUAL_ROWS)
    for repo in repos:
        name = repo["name"]
        if repo.get("fork") or repo.get("archived"):
            continue
        if name in EXCLUDE or name in FEATURED:
            continue

        description = clean(
            repo.get("description")
            or FALLBACK_DESCRIPTIONS.get(name)
            or "No description yet."
        )
        language = clean(repo.get("language") or "—", 24)
        link = f"[{name}]({repo['html_url']})"
        homepage = (repo.get("homepage") or "").strip()
        live = f"[Live]({homepage})" if homepage else "—"
        rows.append(f"| {link} | {description} | `{language}` | {live} |")
        if len(rows) >= MAX_PROJECTS:
            break

    if not rows:
        return "_No public projects to show yet._"

    header = [
        "| Project | Description | Stack | Demo |",
        "| :------ | :---------- | :---- | :--- |",
    ]
    return "\n".join(header + rows)


def main() -> int:
    text = README.read_text(encoding="utf-8")
    if START not in text or END not in text:
        print(f"Markers not found in {README}; nothing to do.")
        return 0

    repos = fetch_repos(get_owner())
    table = build_table(repos)
    block = f"{START}\n{table}\n{END}"

    updated = re.sub(
        re.escape(START) + r".*?" + re.escape(END),
        lambda _match: block,
        text,
        flags=re.DOTALL,
    )

    if updated == text:
        print("Project table already up to date.")
        return 0

    README.write_text(updated, encoding="utf-8")
    print("Updated the latest-projects table.")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except urllib.error.URLError as error:  # pragma: no cover - network guard
        print(f"Failed to reach GitHub API: {error}")
        raise SystemExit(1)
