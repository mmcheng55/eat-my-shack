"""
Application Configuration
"""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """
    Application settings.
    These settings are loaded from environment variables.
    """

    # API Settings
    API_V1_STR: str = "/api/v1"
    PROJECT_NAME: str = "Eat The Shack API"
    VERSION: str = "0.1.0"
    DESCRIPTION: str = "FastAPI MVC Template"

    # CORS Settings
    BACKEND_CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:8000"]

    # Database Settings
    DATABASE_URL: str = "sqlite:///./eat_the_shack.db"

    # AI Analysis Settings
    AI_ANALYSIS_BACKEND_URL: str = "http://localhost:8001"
    GRAPHQL_DATABASE_URL: str = ""
    FEATHERLESS_API_KEY: str | None = None
    FEATHERLESS_BASE_URL: str | None = None
    FEATHERLESS_MODEL: str | None = None

    # Security Settings
    SECRET_KEY: str = "your-secret-key-change-this-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30

    # S3 Settings
    S3_BUCKET_NAME: str
    S3_BUCKET_REGION: str
    S3_LINK_EXPIRATION_SECONDS: int = 3600

    # Neo4j Settings
    NEO4J_URI: str
    NEO4J_USERNAME: str
    NEO4J_PASSWORD: str

    # Environment
    ENVIRONMENT: str = "development"
    DEBUG: bool = True

    class Config:
        env_file = ".env"
        case_sensitive = True


settings = Settings()
