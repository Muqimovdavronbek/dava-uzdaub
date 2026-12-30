from __future__ import annotations

import json
import os
from pathlib import Path
from pydantic import BaseModel, Field

BASE_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = BASE_DIR / "workspace_data"
JOBS_DIR = DATA_DIR / "jobs"
UPLOADS_DIR = DATA_DIR / "uploads"
PREVIEWS_DIR = DATA_DIR / "previews"
DB_PATH = DATA_DIR / "uzdub.db"
SETTINGS_PATH = DATA_DIR / "settings.json"

for _d in (DATA_DIR, JOBS_DIR, UPLOADS_DIR, PREVIEWS_DIR):
    _d.mkdir(parents=True, exist_ok=True)


class StudioSettings(BaseModel):
    engine_mode: str = Field(default="free", description="'free' (0-key) or 'pro' (Gemini/ElevenLabs)")
    whisper_model: str = Field(default="base", description="tiny | base | small | medium")
    chunk_duration_sec: int = Field(default=600, ge=60, le=900)
    ducking_level: float = Field(default=0.22, ge=0.0, le=0.8)
    default_dub_mode: str = Field(default="multi_speaker", description="single_narrator | multi_speaker")
    default_narrator_preset: str = Field(default="cinema_baritone")
    default_subtitle_style: str = Field(default="cinema_gold")
    default_subtitle_mode: str = Field(default="soft", description="soft | hard | both")
    default_output_format: str = Field(default="mkv", description="mkv | mp4")
    use_embedded_subtitles: bool = Field(default=True)
    # Optional Pro keys (NEVER required for out-of-the-box usage)
    gemini_api_key: str = Field(default="")
    elevenlabs_api_key: str = Field(default="")


def load_settings() -> StudioSettings:
    data: dict = {}
    if SETTINGS_PATH.exists():
        try:
            data = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except Exception:
            data = {}
    # Environment variables act as fallback if UI setting is empty
    if not data.get("gemini_api_key") and os.getenv("GEMINI_API_KEY"):
        data["gemini_api_key"] = os.getenv("GEMINI_API_KEY", "")
    if not data.get("elevenlabs_api_key") and os.getenv("ELEVENLABS_API_KEY"):
        data["elevenlabs_api_key"] = os.getenv("ELEVENLABS_API_KEY", "")
    return StudioSettings(**data)


def save_settings(settings: StudioSettings) -> StudioSettings:
    SETTINGS_PATH.write_text(
        json.dumps(settings.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return settings
