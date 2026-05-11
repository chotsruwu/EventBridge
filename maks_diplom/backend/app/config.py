from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql://eventbridge:eventbridge@localhost:5432/eventbridge"
    app_name: str = "EventBridge"
    debug: bool = False
    secret_key: str = "change-me-in-production-use-long-random-string"
    jwt_secret_key: str = ""
    jwt_expire_minutes: int = 60 * 24 * 7
    cookie_secure: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    mail_from: str = "noreply@example.com"


settings = Settings()
