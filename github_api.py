"""A small GitHub REST client for /project and /issue.

The token comes from GITHUB_TOKEN in .env. It is only ever sent to GitHub,
and it is never put in a message, a log line or an error text.
"""

import asyncio
import re

import aiohttp

# owner/name, for example WaleedSaleh2/my-discord-server
REPO_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")


class GitHubError(Exception):
    """The message is safe to show to the members."""


class GitHub:
    base_url = "https://api.github.com"

    def __init__(self, token):
        self._token = (token or "").strip().strip("\"'")
        self._session = None

    @property
    def configured(self):
        return bool(self._token)

    async def start(self):
        self._session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=15),
            headers={
                "Authorization": f"Bearer {self._token}",
                "Accept": "application/vnd.github+json",
                "X-GitHub-Api-Version": "2022-11-28",
                "User-Agent": "discord-server-bot",
            },
        )

    async def close(self):
        if self._session is not None:
            await self._session.close()

    async def _request(self, method, path, *, json=None, params=None):
        if not self.configured:
            raise GitHubError("GitHub is not set up (GITHUB_TOKEN is missing).")
        try:
            async with self._session.request(
                method, self.base_url + path, json=json, params=params
            ) as resp:
                if resp.status in (200, 201):
                    return await resp.json()
                status = resp.status
        except (aiohttp.ClientError, asyncio.TimeoutError):
            raise GitHubError("I could not reach GitHub. Try again in a minute.") from None

        if status == 401:
            raise GitHubError("GitHub rejected the token. It may have expired: ask the owner to renew it.")
        if status == 403:
            raise GitHubError("GitHub refused: the token has no permission for this, or the rate limit is reached.")
        if status == 404:
            raise GitHubError("Not found. Check the repository name, and that the token has access to it.")
        if status == 410:
            raise GitHubError("Issues are turned off for this repository.")
        if status == 422:
            raise GitHubError("GitHub did not accept that data.")
        raise GitHubError(f"GitHub answered with an error ({status}).")

    async def get_repo(self, repo):
        return await self._request("GET", f"/repos/{repo}")

    async def create_issue(self, repo, title, body):
        return await self._request(
            "POST", f"/repos/{repo}/issues", json={"title": title, "body": body}
        )

    async def list_issues(self, repo, limit=15):
        items = await self._request(
            "GET", f"/repos/{repo}/issues", params={"state": "open", "per_page": 50}
        )
        # GitHub lists pull requests as issues too: leave them out.
        return [i for i in items if "pull_request" not in i][:limit]

    async def close_issue(self, repo, number):
        return await self._request(
            "PATCH", f"/repos/{repo}/issues/{number}", json={"state": "closed"}
        )
