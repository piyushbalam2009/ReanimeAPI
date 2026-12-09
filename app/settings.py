from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    upstream_base_url: str = "https://reanime.cz"
    api_key: str = ""
    request_timeout: float = 15.0
    requests_per_minute: int = 20
    cache_ttl_seconds: int = 600
    max_cache_entries: int = 256
    respect_robots: bool = True
    user_agent: str = "ReanimeAPI/0.1 (+public-metadata; contact operator)"


settings = Settings()
