from __future__ import annotations

import asyncio
import json
import logging
import re
from typing import Any

logger = logging.getLogger(__name__)

DEEP_TRANSLATOR_LANG_MAP = {
    "auto": "auto",
    "zh": "zh-CN",
    "en": "en",
    "ru": "ru",
    "ko": "ko",
    "uz": "uz",
}

TARGET_LANG_NAMES = {
    "uz": "o‘zbek tili (lotin yozuvi)",
    "en": "English",
    "ru": "Russian (русский)",
    "ko": "Korean (한국어)",
    "zh": "Simplified Chinese (简体中文)",
}

UZBEK_POLISH_REPLACEMENTS = [
    (r"\s+([,\.\!\?\:\;])", r"\1"),
    (r"\s{2,}", " "),
    (r"o['`’]", "o‘"),
    (r"O['`’]", "O‘"),
    (r"g['`’]", "g‘"),
    (r"G['`’]", "G‘"),
]


def polish_translated_text(text: str, target_language: str = "uz") -> str:
    import html

    clean = html.unescape(text).strip()
    if target_language == "uz":
        for pat, repl in UZBEK_POLISH_REPLACEMENTS:
            clean = re.sub(pat, repl, clean)
    else:
        clean = re.sub(r"\s+([,\.\!\?\:\;])", r"\1", clean)
        clean = re.sub(r"\s{2,}", " ", clean)
    return clean.strip()


def polish_uzbek_text(text: str) -> str:
    return polish_translated_text(text, target_language="uz")


def apply_glossary_pre(text: str, glossary: list[dict[str, Any]]) -> tuple[str, dict[str, str]]:
    """
    Protects character names and anime/film terminology before machine translation
    using neutral placeholder tokens that survive Google Translate intact.
    """
    placeholders: dict[str, str] = {}
    out = text
    for i, entry in enumerate(glossary):
        src = (entry.get("source_term") or "").strip()
        uz = (entry.get("uzbek_term") or "").strip()
        if not src or not uz:
            continue
        token = f"XZTERM{i}ZX"
        pattern = re.compile(re.escape(src), re.IGNORECASE)
        if pattern.search(out):
            out = pattern.sub(token, out)
            placeholders[token] = uz
    return out, placeholders


def apply_glossary_post(text: str, placeholders: dict[str, str]) -> str:
    out = text
    for token, uz in placeholders.items():
        out = re.sub(re.escape(token), uz, out, flags=re.IGNORECASE)
    return out


def _translate_via_google_gtx(text: str, src_code: str, target_code: str = "uz") -> str:
    import httpx

    url = "https://translate.googleapis.com/translate_a/single"
    params = {
        "client": "gtx",
        "sl": src_code,
        "tl": target_code,
        "dt": "t",
        "q": text,
    }
    resp = httpx.get(url, params=params, timeout=20.0)
    resp.raise_for_status()
    data = resp.json()
    parts = [seg[0] for seg in (data[0] or []) if seg and seg[0]]
    return "".join(parts).strip()


def _translate_via_mymemory(text: str, src_code: str, target_code: str = "uz") -> str:
    import httpx

    lang_src = "en" if src_code == "auto" else src_code
    resp = httpx.get(
        "https://api.mymemory.translated.net/get",
        params={"q": text[:480], "langpair": f"{lang_src}|{target_code}"},
        timeout=20.0,
    )
    resp.raise_for_status()
    data = resp.json()
    return ((data.get("responseData") or {}).get("translatedText") or "").strip()


def _translate_text_zero_key(text: str, src_code: str, target_code: str = "uz") -> str:
    """
    3-tier zero-API-key translation cascade supporting any pair among zh/en/ru/ko/uz:
    1) Google GTX JSON API
    2) deep-translator GoogleTranslator
    3) MyMemory free API
    """
    if src_code != "auto" and src_code.split("-")[0] == target_code.split("-")[0]:
        return text

    try:
        res = _translate_via_google_gtx(text, src_code, target_code)
        if res:
            return res
    except Exception as exc:
        logger.debug("Google GTX xatosi: %s", exc)

    try:
        from deep_translator import GoogleTranslator

        res = GoogleTranslator(source=src_code, target=target_code).translate(text) or ""
        if res.strip():
            return res.strip()
    except Exception as exc:
        logger.debug("deep-translator xatosi: %s", exc)

    try:
        res = _translate_via_mymemory(text, src_code, target_code)
        if res:
            return res
    except Exception as exc:
        logger.debug("MyMemory xatosi: %s", exc)

    return text


def _translate_batch_free_sync(
    texts: list[str],
    source_language: str,
    glossary: list[dict[str, Any]],
    target_language: str = "uz",
) -> list[str]:
    src_code = DEEP_TRANSLATOR_LANG_MAP.get(source_language, "auto")
    tgt_code = DEEP_TRANSLATOR_LANG_MAP.get(target_language, "uz")

    # Protect glossary terms per line
    prepped: list[str] = []
    ph_maps: list[dict[str, str]] = []
    for t in texts:
        p, ph = apply_glossary_pre(t, glossary)
        prepped.append(p)
        ph_maps.append(ph)

    results: list[str] = []
    batch_lines: list[str] = []
    batch_indices: list[int] = []
    batch_chars = 0

    def flush_batch() -> None:
        nonlocal batch_lines, batch_indices, batch_chars
        if not batch_lines:
            return
        translated_lines: list[str] = []
        if len(batch_lines) > 1 and src_code != "auto":
            joined = "\n".join(batch_lines)
            res = _translate_text_zero_key(joined, src_code, tgt_code)
            split_res = [ln.strip() for ln in res.splitlines()]
            if len(split_res) == len(batch_lines) and res != joined:
                translated_lines = split_res

        if not translated_lines:
            for single in batch_lines:
                translated_lines.append(_translate_text_zero_key(single, src_code, tgt_code))

        for idx_in_texts, tr_line in zip(batch_indices, translated_lines):
            restored = apply_glossary_post(tr_line, ph_maps[idx_in_texts])
            results.append(polish_translated_text(restored, target_language))

        batch_lines = []
        batch_indices = []
        batch_chars = 0

    for i, line in enumerate(prepped):
        safe_line = line.replace("\n", " ").strip() or "..."
        if batch_chars + len(safe_line) > 2500 or len(batch_lines) >= 20:
            flush_batch()
        batch_lines.append(safe_line)
        batch_indices.append(i)
        batch_chars += len(safe_line) + 1
    flush_batch()

    return results


def _translate_batch_gemini_sync(
    segments: list[dict[str, Any]],
    source_language: str,
    glossary: list[dict[str, Any]],
    api_key: str,
    target_language: str = "uz",
) -> list[dict[str, str]]:
    """
    Literary cinema/anime translation via Gemini Helium Interactions API into any
    configured target language (Uzbek, English, Russian, Korean, Chinese).
    """
    from google import genai

    client = genai.Client(api_key=api_key)
    glossary_txt = "\n".join(
        f"- {g['source_term']} -> {g['uzbek_term']}" + (f" ({g.get('note', '')})" if g.get("note") else "")
        for g in glossary
    )
    target_label = TARGET_LANG_NAMES.get(target_language, target_language)

    payload = [
        {
            "idx": i,
            "speaker": s.get("speaker_id", "spk_0"),
            "duration_sec": round(max(0.4, float(s["end_sec"]) - float(s["start_sec"])), 2),
            "text": s.get("source_text", ""),
        }
        for i, s in enumerate(segments)
    ]

    prompt = f"""You are a 15-year senior cinema & anime dubbing/subtitle translator.
Translate the following {source_language} dialogue lines into natural, expressive, cinematic {target_label}.

RULES:
1. Keep each line concise and timed to fit duration_sec cleanly.
2. Preserve character tone, formality, and natural movie/anime phrasing (never robotic word-for-word).
3. Detect emotion per line: neutral, happy, sad, angry, excited, whisper.
4. Strictly follow this character/term glossary:
{glossary_txt or '(No custom glossary provided — keep character names consistent)'}

Return ONLY valid JSON:
{{"items": [{{"idx": 0, "translated_text": "...", "emotion": "neutral"}}]}}

DIALOGUE:
{json.dumps(payload, ensure_ascii=False)}
"""

    interaction = client.interactions.create(
        model="gemini-helium",
        input=prompt,
        response_format={
            "type": "text",
            "mime_type": "application/json",
            "schema": {
                "type": "object",
                "properties": {
                    "items": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "idx": {"type": "integer"},
                                "translated_text": {"type": "string"},
                                "emotion": {"type": "string"},
                            },
                            "required": ["idx", "translated_text", "emotion"],
                        },
                    }
                },
                "required": ["items"],
            },
        },
    )
    data = json.loads(interaction.output_text or "{}")
    by_idx = {int(it["idx"]): it for it in data.get("items", [])}
    out: list[dict[str, str]] = []
    for i, seg in enumerate(segments):
        item = by_idx.get(i)
        if item:
            out.append(
                {
                    "uzbek_text": polish_translated_text(item.get("translated_text", ""), target_language),
                    "emotion": item.get("emotion", seg.get("emotion", "neutral")),
                }
            )
        else:
            out.append({"uzbek_text": seg.get("source_text", ""), "emotion": seg.get("emotion", "neutral")})
    return out


async def translate_segments(
    segments: list[dict[str, Any]],
    source_language: str = "auto",
    glossary: list[dict[str, Any]] | None = None,
    engine_mode: str = "free",
    gemini_api_key: str = "",
    target_language: str = "uz",
) -> list[dict[str, Any]]:
    if not segments:
        return segments
    gloss = glossary or []

    if engine_mode == "pro" and gemini_api_key.strip():
        batch_size = 35
        for start in range(0, len(segments), batch_size):
            batch = segments[start : start + batch_size]
            try:
                translated = await asyncio.to_thread(
                    _translate_batch_gemini_sync,
                    batch,
                    source_language,
                    gloss,
                    gemini_api_key.strip(),
                    target_language,
                )
                for seg, tr in zip(batch, translated):
                    seg["uzbek_text"] = tr["uzbek_text"]
                    seg["emotion"] = tr["emotion"]
                continue
            except Exception as exc:
                logger.warning("Gemini tarjima xatosi, bepul tarjimonga o'tilmoqda: %s", exc)
            texts = [s.get("source_text", "") for s in batch]
            free_res = await asyncio.to_thread(
                _translate_batch_free_sync, texts, source_language, gloss, target_language
            )
            for seg, tr_txt in zip(batch, free_res):
                seg["uzbek_text"] = tr_txt
        return segments

    texts = [s.get("source_text", "") for s in segments]
    translated_texts = await asyncio.to_thread(
        _translate_batch_free_sync, texts, source_language, gloss, target_language
    )
    for seg, tr_txt in zip(segments, translated_texts):
        seg["uzbek_text"] = tr_txt
    return segments
