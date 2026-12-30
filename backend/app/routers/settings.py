from __future__ import annotations

from fastapi import APIRouter

from app.config import StudioSettings, load_settings, save_settings

router = APIRouter(prefix="/api/settings", tags=["settings"])


def _mask_key(key: str) -> str:
    k = key.strip()
    if len(k) <= 8:
        return "••••" if k else ""
    return f"{k[:4]}••••{k[-4:]}"


@router.get("")
async def get_settings() -> dict:
    s = load_settings()
    data = s.model_dump()
    data["has_gemini_key"] = bool(s.gemini_api_key.strip())
    data["has_elevenlabs_key"] = bool(s.elevenlabs_api_key.strip())
    data["gemini_api_key_masked"] = _mask_key(s.gemini_api_key)
    data["elevenlabs_api_key_masked"] = _mask_key(s.elevenlabs_api_key)
    # Never leak raw secrets over GET
    data["gemini_api_key"] = ""
    data["elevenlabs_api_key"] = ""
    return data


@router.put("")
async def update_settings(payload: StudioSettings) -> dict:
    current = load_settings()
    merged = payload.model_dump()
    # Preserve existing keys if client sends empty placeholder
    if not merged["gemini_api_key"].strip():
        merged["gemini_api_key"] = current.gemini_api_key
    if not merged["elevenlabs_api_key"].strip():
        merged["elevenlabs_api_key"] = current.elevenlabs_api_key

    saved = save_settings(StudioSettings(**merged))
    return {
        **saved.model_dump(exclude={"gemini_api_key", "elevenlabs_api_key"}),
        "has_gemini_key": bool(saved.gemini_api_key.strip()),
        "has_elevenlabs_key": bool(saved.elevenlabs_api_key.strip()),
        "gemini_api_key_masked": _mask_key(saved.gemini_api_key),
        "elevenlabs_api_key_masked": _mask_key(saved.elevenlabs_api_key),
    }
