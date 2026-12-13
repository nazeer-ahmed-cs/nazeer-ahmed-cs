"""Refresh cache-busting versions on the profile README stats images.

The GitHub stats cards are served by third-party providers with long cache
lifetimes (and GitHub's Camo proxy adds another cache layer). Rotating a `v`
query parameter gives each run a new image URL, which forces a fresh fetch.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

README = Path("README.md")
STATS_URL_RE = re.compile(
    r'https://(?:github-stats-extended\.vercel\.app|streak-stats\.demolab\.com)/[^"\s)]*'
)


def with_cache_buster(url: str, version: str) -> str:
    parts = urlsplit(url)
    query = [(key, value) for key, value in parse_qsl(parts.query, keep_blank_values=True) if key != "v"]
    query.append(("v", version))
    return urlunsplit(parts._replace(query=urlencode(query)))


def main() -> int:
    text = README.read_text(encoding="utf-8")
    version = datetime.now(timezone.utc).strftime("%Y%m%d%H%M")

    matches = 0

    def replace(match: re.Match[str]) -> str:
        nonlocal matches
        matches += 1
        return with_cache_buster(match.group(0), version)

    updated = STATS_URL_RE.sub(replace, text)

    if updated == text:
        print("Stats image URLs already have this cache-busting version.")
        return 0

    README.write_text(updated, encoding="utf-8")
    print(f"Updated {matches} stats image URL(s) with v={version}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
