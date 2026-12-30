from __future__ import annotations

import hashlib
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse

from app.config import PREVIEWS_DIR, load_settings
from app.models import VoicePreviewRequest
from app.pipeline.subtitles import SUBTITLE_STYLES
from app.pipeline.tts import VOICE_PRESETS, list_voice_presets, synthesize_line

router = APIRouter(prefix="/api/voices", tags=["voices"])


@router.get("/presets")
async def get_presets() -> dict:
    return {
        "voices": list_voice_presets(),
        "subtitle_styles": [
            {
                "id": k,
                "name": v["name"],
                "description": v["description"],
            }
            for k, v in SUBTITLE_STYLES.items()
        ],
    }


@router.post("/preview")
async def preview_voice(req: VoicePreviewRequest) -> FileResponse:
    if req.preset_id not in VOICE_PRESETS:
        raise HTTPException(status_code=404, detail="Ovoz profili topilmadi")
    text = req.text.strip()[:300]
    if not text:
        raise HTTPException(status_code=400, detail="Matn bo‘sh")

    h = hashlib.sha256(f"{req.preset_id}:{req.engine_mode}:{text}".encode("utf-8")).hexdigest()[:12]
    out_wav = PREVIEWS_DIR / f"preview_{req.preset_id}_{h}.wav"
    settings = load_settings()

    if not out_wav.exists():
        await synthesize_line(
            text=text,
            out_wav_path=out_wav,
            preset_id=req.preset_id,
            emotion="neutral",
            target_duration_sec=None,
            engine_mode=req.engine_mode,
            gemini_api_key=settings.gemini_api_key,
        )

    return FileResponse(out_wav, media_type="audio/wav", filename=out_wav.name)
