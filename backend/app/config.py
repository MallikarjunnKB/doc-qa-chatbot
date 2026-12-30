"""Central place for all settings. Other files import from here."""

import os
from dataclasses import dataclass,field
from pathlib import Path

from dotenv import load_dotenv

# __file__ is this file's own path. .parent.parent climbs up two folders:
# app/config.py -> app -> backend. So BASE_DIR is the "backend" folder.
BASE_DIR = Path(__file__).resolve().parent.parent

# Read the .env file and load its lines into the computer's environment,
# so that os.getenv("NAME") can find them.
load_dotenv(BASE_DIR / ".env")

@dataclass(frozen=True)
class Settings:
    """A simple container for our settings. frozen=True means it can't be changed by accident."""
    
    app_env: str = os.getenv("APP_ENV", "dev")
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    chat_model: str = os.getenv("CHAT_MODEL", "llama3.2:latest")
    embed_model: str = os.getenv("EMBED_MODEL", "embeddinggemma-2:740m")
    chroma_dir: Path = BASE_DIR / os.getenv("CHROMA_DIR", "chroma_db")
    data_dir: Path = BASE_DIR / "data"
    top_k: int = int(os.getenv("TOP_K", "4"))
    max_distance: float = float(os.getenv("MAX_DISTANCE", "99"))
    max_upload_mb: int = int(os.getenv("MAX_UPLOAD_MB", "10"))
    cors_origins: list[str] = field(default_factory= lambda: [o.strip() for o in os.getenv("CORS_ORIGINS","").split(",") if o.strip()])


# Create ONE shared Settings object. Other files do: from app.config import settings
settings = Settings()