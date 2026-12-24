from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration, loaded from environment variables."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "OpenVitae"

    database_url: str = "postgresql+psycopg2://openvitae:openvitae@localhost:5432/openvitae"

    jwt_secret: str = "change-me-in-production"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60 * 24

    auth_mode: str = "jwt"
    proxy_auth_email_header: str = "Remote-Email"
    proxy_auth_groups_header: str = "Remote-Groups"
    proxy_auth_required_group: str = ""
    proxy_auth_auto_provision: bool = True

    api_token: str = ""

    @property
    def proxy_auth(self) -> bool:
        return self.auth_mode.lower() == "proxy"

    admin_email: str = "admin@openvitae.local"
    admin_password: str = "changeme"

    s3_endpoint_url: str = "http://localhost:9000"
    s3_public_endpoint_url: str = "http://localhost:9000"
    s3_access_key: str = "openvitae"
    s3_secret_key: str = "openvitae-secret"
    s3_bucket: str = "openvitae"
    s3_region: str = "us-east-1"
    presigned_url_expire_seconds: int = 60 * 60
    talk_video_max_mb: int = 4096
    talk_slides_max_mb: int = 200
    attachment_max_mb: int = 500

    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
