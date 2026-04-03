import secrets
import httpx
from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import RedirectResponse, JSONResponse
from app.core.config import settings
from app.core.security import create_access_token, get_github_token
from app.services.github_service import GitHubService
from app.models.schemas import TokenResponse, GitHubUser
from fastapi import Depends

router = APIRouter()

# In-memory state store(use Redis in production)
_oauth_states: set[str] = set()


@router.get("/login", summary="Start GitHub OAuth 2.0 flow")
async def login():
    """
    Redirect the user to GitHub's OAuth authorization page.
    GitHub will redirect back to /auth/callback after the user grants access.
    """
    if not settings.github_client_id:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail="OAuth not configured. Set GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET in .env, or use GITHUB_PAT instead.",
        )

    state = secrets.token_urlsafe(32)
    _oauth_states.add(state)

    auth_url = (
        f"{settings.github_authorize_url}"
        f"?client_id={settings.github_client_id}"
        f"&redirect_uri={settings.github_redirect_uri}"
        f"&scope={settings.github_scopes.replace(' ', '%20')}"
        f"&state={state}"
    )
    return RedirectResponse(url=auth_url)


@router.get("/callback", summary="GitHub OAuth 2.0 callback", response_model=TokenResponse)
async def oauth_callback(
    code: str = Query(..., description="Authorization code from GitHub"),
    state: str = Query(..., description="CSRF state token"),
):
    """
    Handle the GitHub OAuth callback.
    Exchanges the authorization code for an access token and returns
    a signed JWT that embeds the GitHub token.
    """
    # Validate CSRF state
    if state not in _oauth_states:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired OAuth state. Please restart the login flow.",
        )
    _oauth_states.discard(state)

    # Exchange code for GitHub access token
    async with httpx.AsyncClient() as client:
        response = await client.post(
            settings.github_token_url,
            headers={"Accept": "application/json"},
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
                "redirect_uri": settings.github_redirect_uri,
            },
            timeout=10.0,
        )

    if response.status_code != 200:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Failed to exchange code with GitHub",
        )

    token_data = response.json()

    if "error" in token_data:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"GitHub OAuth error: {token_data.get('error_description', token_data['error'])}",
        )

    github_token = token_data["access_token"]
    scope = token_data.get("scope", "")

    # Wrap GitHub token in a signed JWT
    jwt_token = create_access_token(data={"github_token": github_token, "scope": scope})

    return TokenResponse(
        access_token=jwt_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        scope=scope,
    )


@router.get("/me", summary="Get authenticated GitHub user", response_model=GitHubUser)
async def get_me(token: str = Depends(get_github_token)):
    service = GitHubService(token)
    user_data = await service.get_authenticated_user()
    return GitHubUser(**user_data)

@router.post("/pat", summary="Authenticate with a Personal Access Token", response_model=TokenResponse)
async def authenticate_with_pat(pat: str = Query(..., description="GitHub Personal Access Token")):
    """
    Exchange a GitHub PAT for a signed JWT session token.
    This is the simpler alternative to the full OAuth flow.
    The PAT is validated against GitHub before issuing the JWT.
    """
    # Validate PAT by calling /user
    service = GitHubService(pat)
    try:
        await service.get_authenticated_user()
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Personal Access Token",
        )

    jwt_token = create_access_token(data={"github_token": pat, "scope": "pat"})
    return TokenResponse(
        access_token=jwt_token,
        token_type="bearer",
        expires_in=settings.access_token_expire_minutes * 60,
        scope="pat",
    )
