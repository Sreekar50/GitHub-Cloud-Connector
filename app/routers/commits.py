from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from app.core.security import get_github_token
from app.services.github_service import GitHubService
from app.models.schemas import Commit

router = APIRouter()

@router.get(
    "/{owner}/{repo}",
    summary="List commits for a repository",
    response_model=List[Commit],
)
async def list_commits(
    owner: str,
    repo: str,
    branch: Optional[str] = Query(default=None, description="Branch name (defaults to default branch)"),
    per_page: int = Query(default=30, ge=1, le=100),
    page: int = Query(default=1, ge=1),
    token: str = Depends(get_github_token),
):
    """Fetch commits from a repository, optionally filtered by branch."""
    service = GitHubService(token)
    commits = await service.list_commits(
        owner=owner,
        repo=repo,
        branch=branch,
        per_page=per_page,
        page=page,
    )
    return [Commit(**c) for c in commits]
