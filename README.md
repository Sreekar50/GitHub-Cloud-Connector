# GitHub Cloud Connector

A production-ready **GitHub Cloud Connector** built with **Python**, **FastAPI**, and **OAuth 2.0**. It authenticates with GitHub and exposes a clean REST API for interacting with repositories, issues, commits, and pull requests.

---

## Features

- **OAuth 2.0** — Full GitHub authorization code flow with CSRF state validation
- **PAT Support** — Personal Access Token as a simpler alternative
- **JWT Session Tokens** — GitHub tokens are wrapped in signed JWTs (never exposed raw)
- **Repository Management** — List repos for users, orgs, or authenticated user
- **Issue Tracking** — List and create issues
- **Commit History** — Fetch commits per repo/branch
- **Pull Requests** *(Bonus)* — Create pull requests
- **Auto-docs** — Swagger UI at `/docs`, ReDoc at `/redoc`
- **Full test suite** — Mocked unit tests with `pytest`

---

## Project Structure

```
github-connector/
├── app/
│   ├── main.py                 # FastAPI app + router registration
│   ├── core/
│   │   ├── config.py           # Settings via pydantic-settings (.env)
│   │   └── security.py         # JWT creation/validation, token extraction
│   ├── models/
│   │   └── schemas.py          # Pydantic request/response models
│   ├── routers/
│   │   ├── auth.py             # OAuth 2.0 login, callback, PAT auth, /me
│   │   ├── repos.py            # Repository endpoints
│   │   ├── issues.py           # Issue + PR endpoints
│   │   └── commits.py          # Commit endpoints
│   └── services/
│       └── github_service.py   # All GitHub API calls (single responsibility)
├── tests/
│   └── test_api.py             # Full unit test suite
├── .env.example                # Environment variable template
├── requirements.txt
├── pytest.ini
└── README.md
```

---

## Setup Instructions

### 1. Clone & Install

```bash
git clone https://github.com/your-username/github-connector.git
cd github-connector

python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` and choose **one** authentication method:

#### Option A — OAuth 2.0 (Recommended)

1. Go to [GitHub Developer Settings](https://github.com/settings/developers) → **OAuth Apps** → **New OAuth App**
2. Set **Authorization callback URL** to `http://localhost:8000/auth/callback`
3. Copy the **Client ID** and **Client Secret** into `.env`:

```env
GITHUB_CLIENT_ID=your_client_id_here
GITHUB_CLIENT_SECRET=your_client_secret_here
GITHUB_REDIRECT_URI=http://localhost:8000/auth/callback
SECRET_KEY=your-random-secret-key #python -c "import secrets; print(secrets.token_hex(32))
ACCESS_TOKEN_EXPIRE_MINUTES=60 #you can modify it
```

#### Option B — Personal Access Token (Simpler)

1. Go to [GitHub Settings → Tokens](https://github.com/settings/tokens) → **Generate new token (classic)**
2. Select scopes: `repo`, `read:org`, `user`
3. Add to `.env`:

```env
GITHUB_PAT=ghp_your_token_here
SECRET_KEY=your-random-secret-key #python -c "import secrets; print(secrets.token_hex(32))
ACCESS_TOKEN_EXPIRE_MINUTES=60 #you can modify it
```

### 3. Run the Server

```bash
uvicorn app.main:app --reload
```

The API will be available at **http://localhost:8000**

---

## API Endpoints

### Authentication

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/auth/login` | Redirect to GitHub OAuth login page |
| `GET` | `/auth/callback` | OAuth callback — returns JWT token |
| `POST` | `/auth/pat?pat=<token>` | Authenticate with a Personal Access Token |
| `GET` | `/auth/me` | Get authenticated user profile |

### Repositories

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/repos/` | List repos for authenticated user |
| `GET` | `/repos/user/{username}` | List public repos for any user |
| `GET` | `/repos/org/{org}` | List repos for an organisation |
| `GET` | `/repos/{owner}/{repo}` | Get a specific repository |

### Issues

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/issues/{owner}/{repo}` | List issues (`?state=open\|closed\|all`) |
| `POST` | `/issues/` | Create a new issue |

### Commits

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/commits/{owner}/{repo}` | List commits (`?branch=main`) |

### Pull Requests *(Bonus)*

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/issues/pull-request` | Create a pull request |

---

## Authentication Flow

### OAuth 2.0 Flow

```
1. Browser → GET /auth/login
2. Server  → 302 Redirect to https://github.com/login/oauth/authorize
3. User    → Grants access on GitHub
4. GitHub  → GET /auth/callback?code=xxx&state=yyy
5. Server  → Exchanges code for GitHub access_token
6. Server  → Wraps GitHub token in signed JWT
7. Client  → Uses JWT as Bearer token for all subsequent requests
```

### PAT Flow

```
1. Client  → POST /auth/pat?pat=ghp_xxx
2. Server  → Validates PAT against GitHub /user endpoint
3. Server  → Returns signed JWT wrapping the PAT
4. Client  → Uses JWT as Bearer token for all subsequent requests
```

---

## Usage Examples

### Step 1 — Get a JWT token

```bash
# Via PAT (quick)
curl -X POST "http://localhost:8000/auth/pat?pat=ghp_your_token"

# Response:
# { "access_token": "eyJ...", "token_type": "bearer", ... }
```

### Step 2 — Use the token

```bash
export TOKEN="eyJ..."  # paste your access_token here

# List your repositories
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/repos/

# List repos for a user
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/repos/user/octocat

# List issues
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/issues/octocat/Hello-World?state=open"

# Create an issue
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"owner":"octocat","repo":"Hello-World","title":"Found a bug","body":"It crashes on startup"}' \
  http://localhost:8000/issues/

# List commits
curl -H "Authorization: Bearer $TOKEN" \
  "http://localhost:8000/commits/octocat/Hello-World?branch=main"

# Create a pull request (Bonus)
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"owner":"octocat","repo":"Hello-World","title":"New feature","head":"feature/my-branch","base":"main"}' \
  http://localhost:8000/issues/pull-request
```

---

## Manual Testing API's using tools

Once the server is running, open:
- **postman**: http://localhost:8000/
  OR
- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

Click **Authorize** in Swagger/postman, enter `Bearer <your_jwt_token>` to test endpoints interactively. Under **Headers** set `Content-Type: application/json`.Also under Body tab → select raw → select JSON
```
1. For POST /issues/ — Create an Issue
{
  "owner": "your-github-username",
  "repo": "your-repo-name",
  "title": "Bug: App crashes on startup",
  "body": "## Description\nThe app crashes when launched on Windows 11.\n\n## Steps to Reproduce\n1. Clone the repo\n2. Run `python main.py`\n3. See error",
  "labels": ["bug", "high-priority"],
  "assignees": ["your-github-username"]
}
Expected Response (201 Created) as follows:
{
  "id": 2345678901,
  "number": 1,
  "title": "Bug: App crashes on startup",
  "body": "## Description\nThe app crashes...",
  "state": "open",
  "html_url": "https://github.com/your-username/your-repo/issues/1",
  "user": { "login": "your-github-username", ... },
  "labels": [...],
  "created_at": "2026-04-03T10:00:00Z"
}

2. For POST /issues/pull-request — Create a Pull Request
{
  "owner": "your-github-username",
  "repo": "your-repo-name",
  "title": "Feature: Add dark mode",
  "body": "## Summary\nThis PR adds a dark mode toggle to the settings page.\n\n## Changes\n- Added `DarkModeToggle` component\n- Updated theme config",
  "head": "feature/dark-mode",
  "base": "main"
}
Expected Response (201 Created) as follows:
{
  "id": 1234567890,
  "number": 2,
  "title": "Feature: Add dark mode",
  "state": "open",
  "html_url": "https://github.com/your-username/your-repo/pull/2",
  "head": { "ref": "feature/dark-mode", ... },
  "base": { "ref": "main", ... },
  "created_at": "2026-04-03T10:05:00Z"
}
```
---

## Running Tests

```bash
# execute following command in other terminal from same project directory while running the server using 'uvicorn app.main:app --reload' in other terminal
pytest -v
```

Expected output:
```
tests/test_api.py::TestAuthRouter::test_root_health PASSED
tests/test_api.py::TestAuthRouter::test_health_check PASSED
tests/test_api.py::TestAuthRouter::test_pat_auth_success PASSED
tests/test_api.py::TestAuthRouter::test_me_endpoint PASSED
tests/test_api.py::TestReposRouter::test_list_my_repos PASSED
tests/test_api.py::TestReposRouter::test_list_user_repos PASSED
tests/test_api.py::TestReposRouter::test_get_single_repo PASSED
tests/test_api.py::TestReposRouter::test_unauthorized_without_token PASSED
tests/test_api.py::TestIssuesRouter::test_list_issues PASSED
tests/test_api.py::TestIssuesRouter::test_create_issue PASSED
tests/test_api.py::TestIssuesRouter::test_create_issue_missing_title PASSED
tests/test_api.py::TestCommitsRouter::test_list_commits PASSED
```

---

## Security Notes

- GitHub tokens are **never stored** — they live only in signed JWTs
- The `.env` file is in `.gitignore` — never commit it
- The `SECRET_KEY` should be a long random string in production
- OAuth state tokens are validated to prevent CSRF attacks
- In production, replace the in-memory state store with Redis

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.11+ |
| Framework | FastAPI 0.115 |
| Auth | OAuth 2.0 + JWT (python-jose) |
| HTTP Client | httpx (async) |
| Validation | Pydantic v2 |
| Config | pydantic-settings |
| Testing | pytest |
| Server | Uvicorn |
