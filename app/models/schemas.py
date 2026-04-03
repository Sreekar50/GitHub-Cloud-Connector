from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

# Auth

class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    scope: str

class GitHubUser(BaseModel):
    login: str
    id: int
    name: Optional[str] = None
    email: Optional[str] = None
    avatar_url: Optional[str] = None
    public_repos: Optional[int] = None
    followers: Optional[int] = None
    following: Optional[int] = None
    created_at: Optional[datetime] = None

# Repo

class Repository(BaseModel):
    id: int
    name: str
    full_name: str
    description: Optional[str] = None
    private: bool
    html_url: str
    language: Optional[str] = None
    stargazers_count: int = 0
    forks_count: int = 0
    open_issues_count: int = 0
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

# Issues

class CreateIssueRequest(BaseModel):
    owner: str = Field(..., description="Repository owner (user or org)")
    repo: str = Field(..., description="Repository name")
    title: str = Field(..., min_length=1, description="Issue title")
    body: Optional[str] = Field(None, description="Issue description (Markdown supported)")
    labels: Optional[List[str]] = Field(default_factory=list, description="Label names")
    assignees: Optional[List[str]] = Field(default_factory=list, description="Usernames to assign")

class IssueUser(BaseModel):
    login: str
    avatar_url: Optional[str] = None

class Issue(BaseModel):
    id: int
    number: int
    title: str
    body: Optional[str] = None
    state: str
    html_url: str
    user: Optional[IssueUser] = None
    labels: List[dict] = []
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    closed_at: Optional[datetime] = None

# Commits

class CommitAuthor(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    date: Optional[datetime] = None

class CommitDetail(BaseModel):
    message: str
    author: Optional[CommitAuthor] = None

class Commit(BaseModel):
    sha: str
    html_url: str
    commit: CommitDetail
    author: Optional[IssueUser] = None

# Pull Requests (bonus)

class CreatePRRequest(BaseModel):
    owner: str = Field(..., description="Repository owner")
    repo: str = Field(..., description="Repository name")
    title: str = Field(..., min_length=1)
    body: Optional[str] = None
    head: str = Field(..., description="Branch with changes (e.g. 'feature/my-branch')")
    base: str = Field(default="main", description="Target branch to merge into")

class PullRequest(BaseModel):
    id: int
    number: int
    title: str
    body: Optional[str] = None
    state: str
    html_url: str
    head: dict
    base: dict
    created_at: Optional[datetime] = None
