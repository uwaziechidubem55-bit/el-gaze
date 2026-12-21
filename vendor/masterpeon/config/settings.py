from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env")

    database_url: str = "postgresql://master:master@db:5432/masterpeon"
    secret_key: str = "change-me"
    admin_username: str = "change-me"
    admin_password: str = "change-me"
    admin_secret_path: str = "/.x"
    llm_api_key: str = ""
    llm_model: str = "gemini-2.5-flash"
    llm_endpoint: str = "https://generativelanguage.googleapis.com/v1beta"
    minimax_api_key: str = ""
    minimax_model: str = "minimaxai/minimax-m3"
    minimax_endpoint: str = "https://integrate.api.nvidia.com/v1/chat/completions"
    github_token: str = ""
    brave_api_key: str = ""
    base_url: str = "http://localhost:8000"
    upload_base_url: str = ""
    el_gaze_origin: str = "http://127.0.0.1:8765"

    # Product capabilities are not tier-gated or usage-capped. Zero means unlimited.
    tier_limits: dict = {
        tier: {"chats": 0, "tools": ["ALL"], "tool_calls": 0}
        for tier in ("free", "pro", "advance", "master")
    }

settings = Settings()