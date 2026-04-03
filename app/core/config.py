from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    github_client_id: str = ""
    github_client_secret: str = ""
    github_redirect_uri: str = "http://localhost:8000/auth/callback"

    github_authorize_url: str = "https://github.com/login/oauth/authorize"
    github_token_url: str = "https://github.com/login/oauth/access_token"
    github_api_base_url: str = "https://api.github.com"

    github_scopes: str = "repo user read:org"

    # App secret key for JWT session tokens
    secret_key: str = "your-super-secret-key-change-in-production"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # Optional: Personal Access Token (alternative to OAuth)
    github_pat: str = ""

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

@lru_cache()
def get_settings() -> Settings:
    return Settings()

settings = get_settings()
