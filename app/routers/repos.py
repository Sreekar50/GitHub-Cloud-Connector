from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from app.core.security import get_github_token
from app.services.github_service import GitHubService
from app.models.schemas import Repository

router = APIRouter()

@router.get(
    "/",
    summary="List repositories for the authenticated user",
    response_model=List[Repository],
)
async def list_my_repos(
    per_page: int = Query(default=30, ge=1, le=100, description="Results per page"),
    page: int = Query(default=1, ge=1, description="Page number"),
    sort: str = Query(default="updated", description="Sort by: updated, created, pushed, full_name"),
    token: str = Depends(get_github_token),
):
    """Fetch all repositories accessible to the authenticated user."""
    service = GitHubService(token)
    repos = await service.list_user_repos(per_page=per_page, page=page, sort=sort)
    return [Repository(**r) for r in repos]

@router.get(
    "/user/{username}",
    summary="List public repositories for a GitHub user",
    response_model=List[Repository],
)
async def list_user_repos(
    username: str,
    per_page: int = Query(default=30, ge=1, le=100),
    page: int = Query(default=1, ge=1),
    token: str = Depends(get_github_token),
):
    """Fetch public repositories for any GitHub user."""
    service = GitHubService(token)
    repos = await service.list_user_repos(username=username, per_page=per_page, page=page)
    return [Repository(**r) for r in repos]

@router.get(
    "/org/{org}",
    summary="List repositories for a GitHub organisation",
    response_model=List[Repository],
)
async def list_org_repos(
    org: str,
    per_page: int = Query(default=30, ge=1, le=100),
    page: int = Query(default=1, ge=1),
    token: str = Depends(get_github_token),
):
    """Fetch repositories for a GitHub organisation."""
    service = GitHubService(token)
    repos = await service.list_org_repos(org=org, per_page=per_page, page=page)
    return [Repository(**r) for r in repos]

@router.get(
    "/{owner}/{repo}",
    summary="Get a single repository",
    response_model=Repository,
)
async def get_repo(
    owner: str,
    repo: str,
    token: str = Depends(get_github_token),
):
    """Get details for a specific repository."""
    service = GitHubService(token)
    data = await service.get_repo(owner=owner, repo=repo)
    return Repository(**data)
