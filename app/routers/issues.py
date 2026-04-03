from typing import List
from fastapi import APIRouter, Depends, Query
from app.core.security import get_github_token
from app.services.github_service import GitHubService
from app.models.schemas import Issue, CreateIssueRequest, PullRequest, CreatePRRequest

router = APIRouter()

@router.get(
    "/{owner}/{repo}",
    summary="List issues for a repository",
    response_model=List[Issue],
)
async def list_issues(
    owner: str,
    repo: str,
    state: str = Query(default="open", description="Filter by state: open, closed, all"),
    per_page: int = Query(default=30, ge=1, le=100),
    page: int = Query(default=1, ge=1),
    token: str = Depends(get_github_token),
):
    """
    List issues in a repository.
    Note: GitHub's Issues API also returns pull requests.
    Filter results by checking if 'pull_request' key is absent.
    """
    service = GitHubService(token)
    raw_issues = await service.list_issues(
        owner=owner, repo=repo, state=state, per_page=per_page, page=page
    )
    # Exclude pull requests from the issues list
    issues_only = [i for i in raw_issues if "pull_request" not in i]
    return [Issue(**i) for i in issues_only]

@router.post(
    "/",
    summary="Create a new issue",
    response_model=Issue,
    status_code=201,
)
async def create_issue(
    payload: CreateIssueRequest,
    token: str = Depends(get_github_token),
):
    """
    Create a new issue in the specified repository.
    Requires 'repo' scope on the token.
    """
    service = GitHubService(token)
    issue_data = await service.create_issue(
        owner=payload.owner,
        repo=payload.repo,
        title=payload.title,
        body=payload.body,
        labels=payload.labels,
        assignees=payload.assignees,
    )
    return Issue(**issue_data)

# Bonus: Pull Requests

@router.post(
    "/pull-request",
    summary="[Bonus] Create a pull request",
    response_model=PullRequest,
    status_code=201,
    tags=["Pull Requests"],
)
async def create_pull_request(
    payload: CreatePRRequest,
    token: str = Depends(get_github_token),
):
    """
    Create a pull request.
    - head: The branch containing your changes (e.g. `feature/my-feature`)
    - base: The branch you want to merge into (e.g. `main`)
    """
    service = GitHubService(token)
    pr_data = await service.create_pull_request(
        owner=payload.owner,
        repo=payload.repo,
        title=payload.title,
        head=payload.head,
        base=payload.base,
        body=payload.body,
    )
    return PullRequest(**pr_data)
