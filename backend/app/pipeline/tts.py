from __future__ import annotations

import asyncio
import base64
import logging
import subprocess
from pathlib import Path
from typing import Any

from app.pipeline.media import run_ffmpeg

logger = logging.getLogger(__name__)

# 6 curated Cinema & Anime Uzbek Voice Personas (100% Zero-API-Key via Edge-TTS + Studio DSP)
VOICE_PRESETS: dict[str, dict[str, Any]] = {
    "cinema_baritone": {
        "id": "cinema_baritone",
        "name": "Kino Diktor (Chuqur Bariton)",
        "gender": "male",
        "description": "Klassik o‘zbek kino-dublyaj diktori — iliq, vazmin va o‘ziga xos chiroyli ovoz",
        "edge_voice": "uz-UZ-SardorNeural",
        "edge_rate": "-4%",
        "edge_pitch": "-12Hz",
        "gemini_voice": "Charon",
        "dsp_filter": (
            "highpass=f=75,"
            "equalizer=f=150:t=q:w=1.2:g=3.2,"
            "equalizer=f=3200:t=q:w=1.5:g=2.4,"
            "acompressor=threshold=-18dB:ratio=3:attack=12:release=140:makeup=2.2"
        ),
    },
    "hero_male": {
        "id": "hero_male",
        "name": "Bosh Qahramon (Erkak)",
        "gender": "male",
        "description": "Tiniq, ishonchli va energetik bosh qahramon ovozi",
        "edge_voice": "uz-UZ-SardorNeural",
        "edge_rate": "+2%",
        "edge_pitch": "+0Hz",
        "gemini_voice": "Orus",
        "dsp_filter": (
            "highpass=f=85,"
            "equalizer=f=200:t=q:w=1.2:g=1.8,"
            "equalizer=f=3800:t=q:w=1.4:g=2.8,"
            "acompressor=threshold=-17dB:ratio=2.8:attack=10:release=120:makeup=2.0"
        ),
    },
    "anime_youth_male": {
        "id": "anime_youth_male",
        "name": "Yosh Yigit / Anime Qahramon",
        "gender": "male",
        "description": "Jonli, yosh va dinamik anime bosh qahramoni tembri",
        "edge_voice": "uz-UZ-SardorNeural",
        "edge_rate": "+6%",
        "edge_pitch": "+18Hz",
        "gemini_voice": "Puck",
        "dsp_filter": (
            "highpass=f=100,"
            "equalizer=f=4200:t=q:w=1.3:g=3.0,"
            "acompressor=threshold=-16dB:ratio=2.6:attack=8:release=110:makeup=1.8"
        ),
    },
    "hero_female": {
        "id": "hero_female",
        "name": "Bosh Qahramon (Ayol)",
        "gender": "female",
        "description": "Mayin, tabiiy va ifodali ayol qahramon ovozi",
        "edge_voice": "uz-UZ-MadinaNeural",
        "edge_rate": "+0%",
        "edge_pitch": "+0Hz",
        "gemini_voice": "Aoede",
        "dsp_filter": (
            "highpass=f=95,"
            "equalizer=f=240:t=q:w=1.2:g=1.6,"
            "equalizer=f=4000:t=q:w=1.5:g=2.5,"
            "acompressor=threshold=-18dB:ratio=2.8:attack=10:release=120:makeup=2.0"
        ),
    },
    "anime_girl": {
        "id": "anime_girl",
        "name": "Qizaloq / Jonli Anime Ayol",
        "gender": "female",
        "description": "Yorqin, tiniq va quvnoq anime qahramon qiz ovozi",
        "edge_voice": "uz-UZ-MadinaNeural",
        "edge_rate": "+6%",
        "edge_pitch": "+22Hz",
        "gemini_voice": "Leda",
        "dsp_filter": (
            "highpass=f=120,"
            "equalizer=f=4800:t=q:w=1.4:g=2.8,"
            "acompressor=threshold=-17dB:ratio=2.5:attack=8:release=100:makeup=1.8"
        ),
    },
    "warm_female": {
        "id": "warm_female",
        "name": "Vazmin Ayol / Hikoyachi",
        "gender": "female",
        "description": "Iliq, bosiq va chuqur hikoyachi ayol ovozi",
        "edge_voice": "uz-UZ-MadinaNeural",
        "edge_rate": "-5%",
        "edge_pitch": "-14Hz",
        "gemini_voice": "Sulafat",
        "dsp_filter": (
            "highpass=f=85,"
            "equalizer=f=180:t=q:w=1.2:g=2.8,"
            "equalizer=f=3400:t=q:w=1.5:g=2.0,"
            "acompressor=threshold=-18dB:ratio=3:attack=12:release=140:makeup=2.2"
        ),
    },
}

EMOTION_RATE_DELTA = {
    "neutral": 0,
    "happy": 4,
    "excited": 7,
    "angry": 6,
    "sad": -7,
    "whisper": -6,
}

EMOTION_STYLE_PROMPT = {
    "neutral": "natural expressive cinema dubbing",
    "happy": "warm cheerful tone",
    "excited": "energetic passionate anime tone",
    "angry": "intense firm dramatic tone",
    "sad": "soft emotional melancholic tone",
    "whisper": "quiet tense whispering tone",
}


def list_voice_presets() -> list[dict[str, Any]]:
    return [
        {
            "id": p["id"],
            "name": p["name"],
            "gender": p["gender"],
            "description": p["description"],
            "edge_voice": p["edge_voice"],
        }
        for p in VOICE_PRESETS.values()
    ]


def _combine_rate(base_rate: str, delta_pct: int) -> str:
    try:
        base = int(base_rate.replace("%", "").replace("+", ""))
    except ValueError:
        base = 0
    val = max(-25, min(30, base + delta_pct))
    return f"+{val}%" if val >= 0 else f"{val}%"


async def _get_audio_duration(path: Path) -> float:
    code, out, _ = await run_ffmpeg(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        check=False,
    )
    if code == 0 and out.strip():
        try:
            return float(out.strip())
        except ValueError:
            pass
    return 0.0


async def _synthesize_edge_tts_raw(
    text: str,
    preset: dict[str, Any],
    emotion: str,
    raw_mp3_path: Path,
) -> None:
    import re
    import edge_tts

    # Normalize Uzbek curly apostrophes and strip stray CJK/Hangul symbols that uz-UZ neural voices reject
    safe_text = text.replace("‘", "'").replace("’", "'").replace("ʻ", "'").replace("ʼ", "'")
    safe_text = re.sub(r"[\u3000-\u9fff\uac00-\ud7af\u1100-\u11ff]+", " ", safe_text)
    safe_text = re.sub(r"\s+", " ", safe_text).strip() or "..."

    rate = _combine_rate(preset["edge_rate"], EMOTION_RATE_DELTA.get(emotion, 0))
    pitch = preset["edge_pitch"]
    vol = "-12%" if emotion == "whisper" else ("+8%" if emotion in ("excited", "angry") else "+0%")

    last_err: Exception | None = None
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(
                text=safe_text,
                voice=preset["edge_voice"],
                rate=rate,
                pitch=pitch,
                volume=vol,
            )
            await communicate.save(str(raw_mp3_path))
            if raw_mp3_path.exists() and raw_mp3_path.stat().st_size > 200:
                return
        except Exception as exc:
            last_err = exc
            await asyncio.sleep(0.6 * (attempt + 1))
    raise RuntimeError(f"Edge-TTS xatosi: {last_err}")


def _synthesize_gemini_tts_sync(
    text: str,
    preset: dict[str, Any],
    emotion: str,
    api_key: str,
    raw_wav_path: Path,
    custom_voice_id: str = "",
) -> None:
    from google import genai

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    voice_name = custom_voice_id or preset.get("gemini_voice", "Charon")
    style = EMOTION_STYLE_PROMPT.get(emotion, "natural cinema dubbing")

    interaction = client.interactions.create(
        model="gemini-3.8-flash-lite-tts",
        input=[
            {
                "type": "text",
                "text": text,
                "annotations": [
                    {
                        "type": "speech_metadata",
                        "style": style,
                    }
                ],
            }
        ],
        generation_config={
            "speech_config": {
                "voice_config": {
                    "prebuilt_voice_config": {"voice_name": voice_name}
                }
            }
        },
    )
    if not interaction.output_audio or not interaction.output_audio.data:
        raise RuntimeError("Gemini TTS bo‘sh audio qaytardi")
    raw_wav_path.write_bytes(base64.b64decode(interaction.output_audio.data))


async def _apply_studio_dsp_and_sync(
    raw_path: Path,
    out_wav_path: Path,
    preset: dict[str, Any],
    target_duration_sec: float | None = None,
) -> Path:
    """
    Applies broadcast cinema DSP (warm EQ, compressor, trim leading/trailing silence)
    and gentle pitch-preserving time-stretch (atempo <= 1.28x) if Uzbek speech
    slightly exceeds the original dialogue slot.
    Outputs clean 48kHz stereo PCM WAV ready for zero-drift timeline mixing.
    """
    raw_dur = await _get_audio_duration(raw_path)
    filters = [
        "silenceremove=start_periods=1:start_threshold=-45dB:detection=peak",
        preset["dsp_filter"],
    ]

    if target_duration_sec and target_duration_sec > 0.35 and raw_dur > target_duration_sec * 1.04:
        ratio = raw_dur / target_duration_sec
        # Cap speed-up at 1.28x so voices always stay natural and pleasant
        tempo = min(1.28, max(1.0, ratio))
        if tempo > 1.02:
            filters.append(f"atempo={tempo:.3f}")

    filters.append("alimiter=limit=0.92:level=disabled")

    await run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(raw_path),
            "-af",
            ",".join(filters),
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(out_wav_path),
        ]
    )
    return out_wav_path


async def synthesize_line(
    text: str,
    out_wav_path: Path,
    preset_id: str = "cinema_baritone",
    emotion: str = "neutral",
    target_duration_sec: float | None = None,
    engine_mode: str = "free",
    gemini_api_key: str = "",
    custom_voice_id: str = "",
) -> Path:
    clean_text = (text or "").strip()
    if not clean_text:
        raise ValueError("Bo‘sh matnni ovozlashtirib bo‘lmaydi")

    preset = VOICE_PRESETS.get(preset_id, VOICE_PRESETS["cinema_baritone"])
    out_wav_path.parent.mkdir(parents=True, exist_ok=True)

    raw_audio = out_wav_path.with_suffix(".raw.mp3")
    used_pro = False

    if engine_mode == "pro" and gemini_api_key.strip():
        raw_wav = out_wav_path.with_suffix(".raw.wav")
        try:
            await asyncio.to_thread(
                _synthesize_gemini_tts_sync,
                clean_text,
                preset,
                emotion,
                gemini_api_key.strip(),
                raw_wav,
                custom_voice_id,
            )
            raw_audio = raw_wav
            used_pro = True
        except Exception as exc:
            logger.warning("Gemini TTS xatosi, bepul Edge-TTSga o'tilmoqda: %s", exc)

    if not used_pro:
        await _synthesize_edge_tts_raw(clean_text, preset, emotion, raw_audio)

    try:
        await _apply_studio_dsp_and_sync(raw_audio, out_wav_path, preset, target_duration_sec)
    finally:
        if raw_audio.exists():
            raw_audio.unlink(missing_ok=True)

    return out_wav_path
