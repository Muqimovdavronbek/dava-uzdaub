from __future__ import annotations

import asyncio
import gc
import logging
from pathlib import Path
from typing import Any, Optional

logger = logging.getLogger(__name__)

# Singleton cache so we don't reload Whisper weights on every 10-min chunk
_WHISPER_CACHE: dict[str, Any] = {}

WHISPER_LANG_MAP = {
    "auto": None,
    "zh": "zh",
    "en": "en",
    "ru": "ru",
    "ko": "ko",
}

GEMINI_BCP47_MAP = {
    "zh": ["zh-CN"],
    "en": ["en-US"],
    "ru": ["ru-RU"],
    "ko": ["ko-KR"],
}


def _get_whisper_model(model_size: str):
    if model_size in _WHISPER_CACHE:
        return _WHISPER_CACHE[model_size]

    # Unload any previous size to keep 8GB RAM safe
    _WHISPER_CACHE.clear()
    gc.collect()

    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError(
            "Lokal nutqni aniqlash uchun 'faster-whisper' paketi o‘rnatilmagan. "
            "Terminalda ishga tushiring: /home/admin3011/uzdub-studio/backend/.venv/bin/pip install faster-whisper"
        ) from exc

    model = WhisperModel(
        model_size,
        device="cpu",
        compute_type="int8",
        cpu_threads=4,
        num_workers=1,
    )
    _WHISPER_CACHE[model_size] = model
    return model


def _read_wav_as_float32(wav_path: Path):
    import wave
    import numpy as np

    with wave.open(str(wav_path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def _transcribe_chunk_whisper_sync(
    chunk_wav: Path,
    chunk_offset_sec: float,
    source_language: str,
    model_size: str,
) -> tuple[list[dict[str, Any]], str]:
    model = _get_whisper_model(model_size)
    lang = WHISPER_LANG_MAP.get(source_language)
    audio_np = _read_wav_as_float32(chunk_wav)
    seg_iter, info = model.transcribe(
        audio_np,
        language=lang,
        task="transcribe",
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 420, "speech_pad_ms": 180},
        beam_size=3,
        condition_on_previous_text=False,
    )
    detected_lang = getattr(info, "language", None) or (source_language if source_language != "auto" else "en")

    results: list[dict[str, Any]] = []
    idx = 0
    for seg in seg_iter:
        text = (seg.text or "").strip()
        if not text:
            continue
        start = round(float(seg.start) + chunk_offset_sec, 3)
        end = round(float(seg.end) + chunk_offset_sec, 3)
        if end <= start:
            end = round(start + 0.5, 3)
        results.append(
            {
                "idx": idx,
                "start_sec": start,
                "end_sec": end,
                "source_text": text,
                "speaker_id": "spk_0",
            }
        )
        idx += 1
    return results, detected_lang


def _transcribe_chunk_gemini_sync(
    chunk_wav: Path,
    chunk_offset_sec: float,
    source_language: str,
    api_key: str,
) -> tuple[list[dict[str, Any]], str]:
    from google import genai

    client = genai.Client(api_key=api_key, http_options={"api_version": "v1beta"})
    audio_file = client.files.upload(file=str(chunk_wav))

    t_cfg: dict[str, Any] = {
        "mode": {
            "type": "verbatim",
            "timestamp_granularities": ["word"],
            "diarization_mode": "speaker",
        }
    }
    if source_language in GEMINI_BCP47_MAP:
        t_cfg["language_codes"] = GEMINI_BCP47_MAP[source_language]

    interaction = client.interactions.create(
        model="gemini-transcribe-1",
        input=[{"type": "audio", "uri": audio_file.uri, "mime_type": audio_file.mime_type or "audio/wav"}],
        generation_config={"transcription_config": t_cfg},
    )

    segments: list[dict[str, Any]] = []
    detected_lang = source_language if source_language != "auto" else "en"

    # Parse word_info / speaker spans using UTF-8 byte offsets per Gemini Transcribe 1 spec
    words_parsed: list[dict[str, Any]] = []
    for step in getattr(interaction, "steps", []) or []:
        if getattr(step, "type", "") != "model_output":
            continue
        for item in getattr(step, "content", []) or []:
            text = getattr(item, "text", None)
            if not text:
                continue
            text_bytes = text.encode("utf-8")
            word_infos = getattr(item, "word_info", None) or getattr(item, "annotations", None) or []
            for wi in word_infos:
                w_start = getattr(wi, "start_offset", None)
                w_end = getattr(wi, "end_offset", None)
                s_idx = getattr(wi, "start_index", None)
                e_idx = getattr(wi, "end_index", None)
                spk = getattr(wi, "speaker", None) or "spk:0"
                w_lang = getattr(wi, "language_code", None)
                if w_lang and detected_lang == "auto":
                    detected_lang = w_lang.split("-")[0]
                if s_idx is not None and e_idx is not None:
                    w_txt = text_bytes[int(s_idx) : int(e_idx)].decode("utf-8", errors="replace").strip()
                else:
                    w_txt = ""
                if not w_txt:
                    continue
                st_f = _parse_duration(w_start)
                en_f = _parse_duration(w_end)
                words_parsed.append(
                    {
                        "word": w_txt,
                        "start": st_f,
                        "end": en_f if en_f > st_f else st_f + 0.25,
                        "speaker": spk.replace(":", "_"),
                    }
                )

    if words_parsed:
        # Group consecutive words by speaker & natural pauses (>0.75s) or sentence punctuation
        cur: Optional[dict[str, Any]] = None
        idx = 0
        for w in words_parsed:
            should_split = False
            if cur is None:
                should_split = True
            elif w["speaker"] != cur["speaker_id"]:
                should_split = True
            elif (w["start"] - cur["end_sec"]) > 0.75:
                should_split = True
            elif (w["end"] - cur["start_sec"]) > 7.5:
                should_split = True
            elif cur["source_text"] and cur["source_text"][-1] in ".!?。！？":
                should_split = True

            if should_split:
                if cur:
                    segments.append(cur)
                cur = {
                    "idx": idx,
                    "start_sec": round(w["start"] + chunk_offset_sec, 3),
                    "end_sec": round(w["end"] + chunk_offset_sec, 3),
                    "source_text": w["word"],
                    "speaker_id": w["speaker"],
                }
                idx += 1
            else:
                cur["source_text"] = (cur["source_text"] + " " + w["word"]).strip()
                cur["end_sec"] = round(w["end"] + chunk_offset_sec, 3)
        if cur:
            segments.append(cur)
    elif interaction.output_text:
        segments.append(
            {
                "idx": 0,
                "start_sec": round(chunk_offset_sec, 3),
                "end_sec": round(chunk_offset_sec + 5.0, 3),
                "source_text": interaction.output_text.strip(),
                "speaker_id": "spk_0",
            }
        )

    return segments, detected_lang


def _parse_duration(val: Any) -> float:
    if val is None:
        return 0.0
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if s.endswith("s"):
        try:
            return float(s[:-1])
        except ValueError:
            return 0.0
    try:
        return float(s)
    except ValueError:
        return 0.0


async def transcribe_chunk(
    chunk_wav: Path,
    chunk_offset_sec: float,
    source_language: str = "auto",
    engine_mode: str = "free",
    whisper_model: str = "base",
    gemini_api_key: str = "",
) -> tuple[list[dict[str, Any]], str]:
    """
    Zero-API-Key default uses local faster-whisper (INT8 CPU).
    If engine_mode == 'pro' and gemini_api_key is configured, uses gemini-transcribe-1
    with native speaker diarization and falls back cleanly to faster-whisper on error.
    """
    if engine_mode == "pro" and gemini_api_key.strip():
        try:
            return await asyncio.to_thread(
                _transcribe_chunk_gemini_sync,
                chunk_wav,
                chunk_offset_sec,
                source_language,
                gemini_api_key.strip(),
            )
        except Exception as exc:
            logger.warning("Gemini Transcribe xatosi, lokal faster-whisperga o'tilmoqda: %s", exc)

    return await asyncio.to_thread(
        _transcribe_chunk_whisper_sync,
        chunk_wav,
        chunk_offset_sec,
        source_language,
        whisper_model,
    )
