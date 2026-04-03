import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient
from app.main import app
from app.core.security import create_access_token
from app.core.config import settings

client = TestClient(app)

def make_auth_headers(github_token: str = "fake-github-token") -> dict:
    """Helper to create JWT-wrapped auth headers."""
    jwt = create_access_token({"github_token": github_token})
    return {"Authorization": f"Bearer {jwt}"}

# Auth

class TestAuthRouter:
    def test_root_health(self):
        resp = client.get("/")
        assert resp.status_code == 200
        assert "GitHub Cloud Connector" in resp.json()["message"]

    def test_health_check(self):
        resp = client.get("/health")
        assert resp.status_code == 200
        assert resp.json()["status"] == "healthy"

    def test_login_redirect_no_config(self):
        """Without GITHUB_CLIENT_ID configured, /auth/login returns 501."""
        resp = client.get("/auth/login", follow_redirects=False)
        assert resp.status_code in (307, 501)

    @patch("app.routers.auth.GitHubService")
    def test_pat_auth_success(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.get_authenticated_user.return_value = {"login": "testuser", "id": 1}
        mock_service_cls.return_value = mock_service

        resp = client.post("/auth/pat?pat=ghp_faketoken123")
        assert resp.status_code == 200
        data = resp.json()
        assert "access_token" in data
        assert data["token_type"] == "bearer"

    @patch("app.routers.auth.GitHubService")
    def test_me_endpoint(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.get_authenticated_user.return_value = {
            "login": "octocat",
            "id": 1,
            "name": "The Octocat",
            "email": "octocat@github.com",
            "avatar_url": "https://avatars.githubusercontent.com/u/583231",
            "public_repos": 8,
            "followers": 17403,
            "following": 9,
            "created_at": "2011-01-25T18:44:36Z",
        }
        mock_service_cls.return_value = mock_service

        resp = client.get("/auth/me", headers=make_auth_headers())
        assert resp.status_code == 200
        assert resp.json()["login"] == "octocat"

# Repo

MOCK_REPO = {
    "id": 123,
    "name": "Hello-World",
    "full_name": "octocat/Hello-World",
    "description": "My first repository",
    "private": False,
    "html_url": "https://github.com/octocat/Hello-World",
    "language": "Python",
    "stargazers_count": 100,
    "forks_count": 30,
    "open_issues_count": 5,
    "created_at": "2011-01-26T19:01:12Z",
    "updated_at": "2024-01-01T00:00:00Z",
}

class TestReposRouter:
    @patch("app.routers.repos.GitHubService")
    def test_list_my_repos(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.list_user_repos.return_value = [MOCK_REPO]
        mock_service_cls.return_value = mock_service

        resp = client.get("/repos/", headers=make_auth_headers())
        assert resp.status_code == 200
        assert len(resp.json()) == 1
        assert resp.json()[0]["name"] == "Hello-World"

    @patch("app.routers.repos.GitHubService")
    def test_list_user_repos(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.list_user_repos.return_value = [MOCK_REPO]
        mock_service_cls.return_value = mock_service

        resp = client.get("/repos/user/octocat", headers=make_auth_headers())
        assert resp.status_code == 200

    @patch("app.routers.repos.GitHubService")
    def test_get_single_repo(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.get_repo.return_value = MOCK_REPO
        mock_service_cls.return_value = mock_service

        resp = client.get("/repos/octocat/Hello-World", headers=make_auth_headers())
        assert resp.status_code == 200
        assert resp.json()["full_name"] == "octocat/Hello-World"

    def test_unauthorized_without_token(self):
        # Patch out the PAT fallback so the endpoint truly has no credentials
        with patch("app.core.security.settings") as mock_settings:
            mock_settings.github_pat = ""
            mock_settings.secret_key = settings.secret_key
            mock_settings.algorithm = settings.algorithm
            resp = client.get("/repos/")
        assert resp.status_code == 401

# Issues

MOCK_ISSUE = {
    "id": 1,
    "number": 42,
    "title": "Bug: something is broken",
    "body": "Details here",
    "state": "open",
    "html_url": "https://github.com/octocat/Hello-World/issues/42",
    "user": {"login": "octocat", "avatar_url": "https://avatars.githubusercontent.com/u/583231"},
    "labels": [],
    "created_at": "2024-01-01T00:00:00Z",
    "updated_at": "2024-01-01T00:00:00Z",
    "closed_at": None,
}

class TestIssuesRouter:
    @patch("app.routers.issues.GitHubService")
    def test_list_issues(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.list_issues.return_value = [MOCK_ISSUE]
        mock_service_cls.return_value = mock_service

        resp = client.get("/issues/octocat/Hello-World", headers=make_auth_headers())
        assert resp.status_code == 200
        assert resp.json()[0]["number"] == 42

    @patch("app.routers.issues.GitHubService")
    def test_create_issue(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.create_issue.return_value = MOCK_ISSUE
        mock_service_cls.return_value = mock_service

        resp = client.post(
            "/issues/",
            json={
                "owner": "octocat",
                "repo": "Hello-World",
                "title": "Bug: something is broken",
                "body": "Details here",
            },
            headers=make_auth_headers(),
        )
        assert resp.status_code == 201
        assert resp.json()["title"] == "Bug: something is broken"

    def test_create_issue_missing_title(self):
        resp = client.post(
            "/issues/",
            json={"owner": "octocat", "repo": "Hello-World", "title": ""},
            headers=make_auth_headers(),
        )
        assert resp.status_code == 422  # Validation error

# Commits

MOCK_COMMIT = {
    "sha": "abc123def456",
    "html_url": "https://github.com/octocat/Hello-World/commit/abc123def456",
    "commit": {
        "message": "Fix: resolved the bug",
        "author": {"name": "Monalisa Octocat", "email": "support@github.com", "date": "2024-01-01T00:00:00Z"},
    },
    "author": {"login": "octocat", "avatar_url": "https://avatars.githubusercontent.com/u/583231"},
}

class TestCommitsRouter:
    @patch("app.routers.commits.GitHubService")
    def test_list_commits(self, mock_service_cls):
        mock_service = AsyncMock()
        mock_service.list_commits.return_value = [MOCK_COMMIT]
        mock_service_cls.return_value = mock_service

        resp = client.get("/commits/octocat/Hello-World", headers=make_auth_headers())
        assert resp.status_code == 200
        assert resp.json()[0]["sha"] == "abc123def456"
