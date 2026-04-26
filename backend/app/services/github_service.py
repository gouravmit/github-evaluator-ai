from __future__ import annotations

import asyncio
import base64
from collections.abc import Iterable
from datetime import datetime

import httpx

from backend.app.models.schemas import GitHubProfile, GitHubRepository
from backend.app.services.config import Settings


class GitHubServiceError(Exception):
    def __init__(self, detail: str, status_code: int = 500) -> None:
        self.detail = detail
        self.status_code = status_code
        super().__init__(detail)


class GitHubDataService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self._language_semaphore = asyncio.Semaphore(8)
        self._readme_semaphore = asyncio.Semaphore(4)

    async def fetch_profile(self, username: str) -> GitHubProfile:
        headers = {
            "Accept": "application/vnd.github+json",
            "User-Agent": "github-evaluator",
            "X-GitHub-Api-Version": "2022-11-28",
        }

        if self.settings.github_api_token:
            headers["Authorization"] = f"Bearer {self.settings.github_api_token}"

        async with httpx.AsyncClient(
            base_url=self.settings.github_api_base_url,
            headers=headers,
            timeout=self.settings.request_timeout_seconds,
        ) as client:
            repositories = await self._fetch_repositories(client, username)
            await self._hydrate_languages(client, repositories)

            featured_repositories = self._select_featured_repositories(repositories)
            await self._hydrate_readmes(client, featured_repositories)

        return GitHubProfile(
            username=username,
            repositories=repositories,
            featured_repositories=featured_repositories,
        )

    async def _fetch_repositories(
        self,
        client: httpx.AsyncClient,
        username: str,
    ) -> list[GitHubRepository]:
        repositories: list[GitHubRepository] = []
        per_page = 100

        for page in range(1, 11):
            response = await client.get(
                f"/users/{username}/repos",
                params={"per_page": per_page, "page": page, "sort": "updated"},
            )

            if response.status_code == 404:
                raise GitHubServiceError("GitHub user not found.", status_code=404)

            if response.status_code == 403:
                raise GitHubServiceError(
                    "GitHub API rate limit reached. Add GITHUB_API_TOKEN to increase limits.",
                    status_code=429,
                )

            if response.status_code >= 400:
                raise GitHubServiceError(
                    f"GitHub API request failed with status {response.status_code}.",
                    status_code=502,
                )

            page_payload = response.json()
            if not isinstance(page_payload, list):
                raise GitHubServiceError("Unexpected response from GitHub repositories API.", status_code=502)

            repositories.extend(self._map_repositories(page_payload))

            if len(page_payload) < per_page:
                break

        return repositories

    def _map_repositories(self, payload: Iterable[dict]) -> list[GitHubRepository]:
        repositories: list[GitHubRepository] = []

        for repo in payload:
            owner = (repo.get("owner") or {}).get("login", "")
            repositories.append(
                GitHubRepository(
                    owner=owner,
                    name=repo.get("name", ""),
                    full_name=repo.get("full_name", f"{owner}/{repo.get('name', '')}"),
                    html_url=repo.get("html_url", ""),
                    description=repo.get("description"),
                    is_fork=bool(repo.get("fork")),
                    stars=repo.get("stargazers_count", 0) or 0,
                    forks=repo.get("forks_count", 0) or 0,
                    primary_language=repo.get("language"),
                    last_updated=datetime.fromisoformat(
                        (repo.get("updated_at") or "").replace("Z", "+00:00")
                    ),
                )
            )

        return repositories

    async def _hydrate_languages(
        self,
        client: httpx.AsyncClient,
        repositories: list[GitHubRepository],
    ) -> None:
        async def load_languages(repo: GitHubRepository) -> None:
            async with self._language_semaphore:
                response = await client.get(f"/repos/{repo.owner}/{repo.name}/languages")
                if response.status_code == 200:
                    payload = response.json()
                    if isinstance(payload, dict):
                        repo.languages = {key: int(value) for key, value in payload.items()}

        await asyncio.gather(*(load_languages(repo) for repo in repositories))

    def _select_featured_repositories(
        self,
        repositories: list[GitHubRepository],
    ) -> list[GitHubRepository]:
        originals = [repository for repository in repositories if not repository.is_fork]
        candidate_repositories = originals or repositories

        ranked = sorted(
            candidate_repositories,
            key=lambda repo: (repo.stars, repo.last_updated.timestamp()),
            reverse=True,
        )
        return ranked[:3]

    async def _hydrate_readmes(
        self,
        client: httpx.AsyncClient,
        repositories: list[GitHubRepository],
    ) -> None:
        async def load_readme(repo: GitHubRepository) -> None:
            async with self._readme_semaphore:
                response = await client.get(f"/repos/{repo.owner}/{repo.name}/readme")

                if response.status_code == 404:
                    repo.has_readme = False
                    repo.readme_content = None
                    return

                if response.status_code != 200:
                    return

                payload = response.json()
                content = payload.get("content")
                encoding = payload.get("encoding")

                if not content or encoding != "base64":
                    return

                try:
                    decoded = base64.b64decode(content).decode("utf-8", errors="ignore")
                except ValueError:
                    return

                repo.has_readme = True
                repo.readme_content = decoded[:12000]

        await asyncio.gather(*(load_readme(repo) for repo in repositories))
