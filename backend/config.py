"""Configuration settings for TalentScout AI application.

This module loads a project-level `.env` file located at the repository root
so environment configuration can be managed outside the `backend/` folder.
"""
from pathlib import Path
import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv


# Determine project root (two levels up from this file: backend/ -> project root)
BASE_DIR = Path(__file__).resolve().parents[1]
DOTENV_PATH = BASE_DIR / ".env"

# Load environment variables from the project root .env if present
if DOTENV_PATH.exists():
    load_dotenv(dotenv_path=DOTENV_PATH)
else:
    # Fall back to default behavior (will still pick up env vars from the environment)
    load_dotenv()


class Settings(BaseSettings):
    """Application settings."""

    openrouter_api_key: str = os.getenv("OPENROUTER_API_KEY", "")
    llm_model: str = os.getenv("LLM_MODEL", "gpt-oss-120b")
    debug: bool = os.getenv("DEBUG", "False").lower() == "true"
    data_dir: str = os.getenv("DATA_DIR", str(BASE_DIR / "data"))

    class Config:
        # Point pydantic to the same dotenv file (optional fallback)
        env_file = str(DOTENV_PATH)


settings = Settings()
