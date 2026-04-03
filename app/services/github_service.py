import httpx
from typing import Optional, List
from fastapi import HTTPException, status
from app.core.config import settings

class GitHubAPIError(Exception):
    def __init__(self, status_code: int, message: str):
        self.status_code = status_code
        self.message = message
        super().__init__(message)

class GitHubService:
    """
    Thin wrapper around the GitHub REST API v3.
    Each method raises HTTPException on failure so routers stay clean.
    """

    BASE_URL = settings.github_api_base_url

    def __init__(self, token: str):
        self.headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        }

    # Internal helpers
    async def _get(self, path: str, params: Optional[dict] = None) -> dict | list:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                f"{self.BASE_URL}{path}",
                headers=self.headers,
                params=params,
                timeout=15.0,
            )
        return self._handle_response(response)

    async def _post(self, path: str, json: dict) -> dict:
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.BASE_URL}{path}",
                headers=self.headers,
                json=json,
                timeout=15.0,
            )
        return self._handle_response(response)

    def _handle_response(self, response: httpx.Response) -> dict | list:
        if response.status_code in (200, 201):
            return response.json()
        error_body = response.json() if response.content else {}
        message = error_body.get("message", response.reason_phrase)
        raise HTTPException(
            status_code=response.status_code,
            detail=f"GitHub API error: {message}",
        )

    # Auth
    async def get_authenticated_user(self) -> dict:
        """Return the authenticated user's profile."""
        return await self._get("/user")

    # Repo
    async def list_user_repos(
        self,
        username: Optional[str] = None,
        per_page: int = 30,
        page: int = 1,
        sort: str = "updated",
    ) -> list:
        """List repos for a user. Defaults to authenticated user."""
        if username:
            path = f"/users/{username}/repos"
        else:
            path = "/user/repos"
        return await self._get(path, params={"per_page": per_page, "page": page, "sort": sort})

    async def list_org_repos(
        self,
        org: str,
        per_page: int = 30,
        page: int = 1,
    ) -> list:
        """List repos for an organisation."""
        return await self._get(
            f"/orgs/{org}/repos",
            params={"per_page": per_page, "page": page},
        )

    async def get_repo(self, owner: str, repo: str) -> dict:
        """Get a single repository."""
        return await self._get(f"/repos/{owner}/{repo}")

    # Issues
    async def list_issues(
        self,
        owner: str,
        repo: str,
        state: str = "open",
        per_page: int = 30,
        page: int = 1,
    ) -> list:
        """List issues for a repository."""
        return await self._get(
            f"/repos/{owner}/{repo}/issues",
            params={"state": state, "per_page": per_page, "page": page},
        )

    async def create_issue(
        self,
        owner: str,
        repo: str,
        title: str,
        body: Optional[str] = None,
        labels: Optional[List[str]] = None,
        assignees: Optional[List[str]] = None,
    ) -> dict:
        """Create a new issue."""
        payload: dict = {"title": title}
        if body:
            payload["body"] = body
        if labels:
            payload["labels"] = labels
        if assignees:
            payload["assignees"] = assignees
        return await self._post(f"/repos/{owner}/{repo}/issues", json=payload)

    # Commits
    async def list_commits(
        self,
        owner: str,
        repo: str,
        branch: Optional[str] = None,
        per_page: int = 30,
        page: int = 1,
    ) -> list:
        """List commits for a repository."""
        params: dict = {"per_page": per_page, "page": page}
        if branch:
            params["sha"] = branch
        return await self._get(f"/repos/{owner}/{repo}/commits", params=params)

    # Pull requests
    async def create_pull_request(
        self,
        owner: str,
        repo: str,
        title: str,
        head: str,
        base: str,
        body: Optional[str] = None,
    ) -> dict:
        """Create a pull request."""
        payload = {"title": title, "head": head, "base": base}
        if body:
            payload["body"] = body
        return await self._post(f"/repos/{owner}/{repo}/pulls", json=payload)
