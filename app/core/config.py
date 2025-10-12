import os
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, EmailStr
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    """Application settings with validation"""

    # Azure OpenAI Configuration
    AZURE_OPENAI_ENDPOINT: str = Field(..., env="AZURE_OPENAI_ENDPOINT")
    AZURE_OPENAI_API_KEY: str = Field(..., env="AZURE_OPENAI_API_KEY")
    AZURE_OPENAI_API_VERSION: str = Field("2024-12-01-preview", env="AZURE_OPENAI_API_VERSION")

    # Model Deployment Names
    AZURE_GPT4_DEPLOYMENT: str = Field("gpt-4", env="AZURE_GPT4_DEPLOYMENT")
    AZURE_GPT35_DEPLOYMENT: str = Field("gpt-35-turbo", env="AZURE_GPT35_DEPLOYMENT")
    AZURE_EMBEDDING_DEPLOYMENT: str = Field("text-embedding-ada", env="AZURE_EMBEDDING_DEPLOYMENT")

    # News API Configuration
    NEWS_API_KEY: str = Field(..., env="NEWS_API_KEY")

    # Email Configuration - NEW
    SMTP_SERVER: str = Field("smtp.gmail.com", env="SMTP_SERVER")
    SMTP_PORT: int = Field(587, ge=1, le=65535, env="SMTP_PORT")
    EMAIL_USERNAME: EmailStr = Field(..., env="EMAIL_USERNAME")
    EMAIL_PASSWORD: str = Field(..., env="EMAIL_PASSWORD")
    EMAIL_FROM_NAME: str = Field("AI News Digest", env="EMAIL_FROM_NAME")
    MAX_EMAILS_PER_HOUR: int = Field(1000, ge=1, le=10000, env="MAX_EMAILS_PER_HOUR")

    # Application Settings
    MAX_ARTICLES_PER_REQUEST: int = Field(default=50, ge=1, le=100)
    MAX_RETRY_ATTEMPTS: int = Field(default=3, ge=1, le=5)
    REQUEST_TIMEOUT: int = Field(default=30, ge=5, le=60)
    CACHE_TTL_HOURS: int = Field(default=24, ge=1, le=168)

    # Rate Limiting
    REQUESTS_PER_MINUTE: int = Field(default=60, ge=10, le=100)

    # Security
    CORS_ORIGINS: List[str] = Field(default=["http://localhost:3000", "http://127.0.0.1:3000"])

    # Logging
    LOG_LEVEL: str = Field(default="INFO", pattern="^(DEBUG|INFO|WARNING|ERROR|CRITICAL)$")

    # Pydantic v2 config
    model_config = SettingsConfigDict(env_file=".env", case_sensitive=False)

    def validate_azure_config(self) -> None:
        """Validate Azure configuration on startup"""
        if not self.AZURE_OPENAI_ENDPOINT:
            raise ValueError("AZURE_OPENAI_ENDPOINT is required")
        if not self.AZURE_OPENAI_API_KEY:
            raise ValueError("AZURE_OPENAI_API_KEY is required")
        if not all([
            self.AZURE_GPT4_DEPLOYMENT,
            self.AZURE_GPT35_DEPLOYMENT,
            self.AZURE_EMBEDDING_DEPLOYMENT
        ]):
            raise ValueError("All Azure model deployment names are required")

    def validate_email_config(self) -> None:
        """Validate email configuration on startup"""
        if not self.EMAIL_USERNAME:
            raise ValueError("EMAIL_USERNAME is required for email functionality")
        if not self.EMAIL_PASSWORD:
            raise ValueError("EMAIL_PASSWORD is required for email functionality")
        # Note: These are warnings, not errors, since email is optional
        if not self.EMAIL_USERNAME or not self.EMAIL_PASSWORD:
            print("⚠️  Email configuration incomplete. Email features will be disabled.")

# Global settings instance
settings = Settings()