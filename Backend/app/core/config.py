import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv
load_dotenv()



def get_env(key: str, default: str | None = None) -> str | None:
    return os.getenv(key, default)


class Settings(BaseSettings):
    environment: str = get_env("ENVIRONMENT", "development")
    database_url: str = get_env("DATABASE_URL", "sqlite:///./campusly.db")
    secret_key: str = get_env("SECRET_KEY")
    algorithm: str = get_env("ALGORITHM", "HS256")   # <-- add this
    access_token_expire_minutes: int = int(get_env("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))
    cors_allowed_origins: str = get_env("CORS_ALLOWED_ORIGINS", "https://campus-base.onrender.com,http://127.0.0.1:5500,http://localhost:3000,http://127.0.0.1:3000")
    cookie_samesite: str = get_env("COOKIE_SAMESITE", "lax")
    cookie_secure: bool = get_env("COOKIE_SECURE", "false").lower() == "true"
    frontend_url: str = get_env("FRONTEND_URL", "https://campus-base.onrender.com")
    eversend_api_base_url: str = get_env("EVERSEND_API_BASE_URL", "https://api.eversend.co/v1")
    eversend_client_id: str | None = get_env("EVERSEND_CLIENT_ID")
    eversend_client_secret: str | None = get_env("EVERSEND_CLIENT_SECRET")
    eversend_webhook_secret: str | None = get_env("EVERSEND_WEBHOOK_SECRET")
    upload_directory: str = get_env("UPLOAD_DIRECTORY", "uploads")
    # Admin credentials (optional) - load from .env
    admin_email: str | None = get_env("ADMIN_EMAIL")
    admin_password: str | None = get_env("ADMIN_PASSWORD")
    admin_phone: str | None = get_env("ADMIN_PHONE", "0764230279")
    admin_name: str | None = get_env("ADMIN_NAME", "Administrator")
    # Email/SMTP configuration
    smtp_host: str = get_env("SMTP_HOST", "localhost")
    smtp_port: int = int(get_env("SMTP_PORT", "587"))
    smtp_user: str | None = get_env("SMTP_USERNAME")
    smtp_password: str | None = get_env("SMTP_PASSWORD")
    smtp_from_email: str = get_env("SMTP_FROM", "noreply@campusly.ug")
    smtp_from_name: str = get_env("SMTP_FROM_NAME", "Campus Base")
    google_client_id: str | None = get_env("GOOGLE_CLIENT_ID")
    google_client_secret: str | None = get_env("GOOGLE_CLIENT_SECRET")
    google_redirect_uri: str | None = get_env("GOOGLE_REDIRECT_URI")
    facebook_app_id: str | None = get_env("FACEBOOK_APP_ID")
    facebook_app_secret: str | None = get_env("FACEBOOK_APP_SECRET")
    facebook_redirect_uri: str | None = get_env("FACEBOOK_REDIRECT_URI")

    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=False,
        extra="ignore",
    )


settings = Settings()
