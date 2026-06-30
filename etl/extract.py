"""
Pulls repository metadata from the GitHub REST API for a given user.

No auth required for public data, but an optional token raises the rate
limit from 60/hr to 5000/hr — worth setting for anything beyond a one-off run.
"""

import httpx

GITHUB_API = "https://api.github.com"


def fetch_repos(username: str, token: str | None = None, per_page: int = 100) -> list[dict]:
    headers = {"Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    repos: list[dict] = []
    page = 1

    with httpx.Client(timeout=10.0) as client:
        while True:
            resp = client.get(
                f"{GITHUB_API}/users/{username}/repos",
                headers=headers,
                params={"per_page": per_page, "page": page, "sort": "updated"},
            )
            resp.raise_for_status()
            batch = resp.json()
            if not batch:
                break
            repos.extend(batch)
            if len(batch) < per_page:
                break
            page += 1

    return repos
