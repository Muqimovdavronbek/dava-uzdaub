from __future__ import annotations

import textwrap
from pathlib import Path
from typing import Any

# ASS colors are in &HAABBGGRR format
SUBTITLE_STYLES: dict[str, dict[str, Any]] = {
    "cinema_gold": {
        "name": "Kino Oltin (Cinema Gold)",
        "description": "Klassik kinoteatr uslubi — iliq oltin harflar, tiniq qora kontur va yumshoq soya",
        "font": "DejaVu Sans",
        "fontsize": 54,
        "primary": "&H006BD8F8",      # Warm Cinema Gold (#F8D86B)
        "secondary": "&H00FFFFFF",
        "outline_color": "&H000D0D12",
        "back_color": "&H90000000",
        "bold": -1,
        "border_style": 1,
        "outline": 3.2,
        "shadow": 2.0,
        "margin_v": 54,
    },
    "anime_clean": {
        "name": "Anime Studiya (Fansub Clean)",
        "description": "Yorqin oq harflar, to‘q ko‘k-qora qalin kontur — anime uchun ideal o‘qilishi",
        "font": "DejaVu Sans",
        "fontsize": 52,
        "primary": "&H00FFFFFF",      # Pure White
        "secondary": "&H00FFD27D",
        "outline_color": "&H0022140B", # Deep navy-black
        "back_color": "&H85000000",
        "bold": -1,
        "border_style": 1,
        "outline": 3.6,
        "shadow": 1.6,
        "margin_v": 48,
    },
    "netflix_white": {
        "name": "Streaming Quti (Netflix Box)",
        "description": "Yarim shaffof qora fon ichida tiniq oq yozuv — yorqin kadrlarda ham mukammal ko‘rinadi",
        "font": "DejaVu Sans",
        "fontsize": 48,
        "primary": "&H00FFFFFF",
        "secondary": "&H00FFFFFF",
        "outline_color": "&H00000000",
        "back_color": "&H75000000",
        "bold": 0,
        "border_style": 3,             # Opaque box
        "outline": 10.0,
        "shadow": 0.0,
        "margin_v": 52,
    },
}


def format_srt_ts(seconds: float) -> str:
    sec = max(0.0, seconds)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    ms = int(round((sec - int(sec)) * 1000))
    if ms >= 1000:
        s += 1
        ms -= 1000
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def format_ass_ts(seconds: float) -> str:
    sec = max(0.0, seconds)
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = int(sec % 60)
    cs = int(round((sec - int(sec)) * 100))
    if cs >= 100:
        s += 1
        cs -= 100
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def wrap_subtitle_lines(text: str, max_chars: int = 44) -> list[str]:
    clean = " ".join(text.strip().split())
    if not clean:
        return []
    lines = textwrap.wrap(clean, width=max_chars, break_long_words=False, break_on_hyphens=False)
    if len(lines) <= 2:
        return lines
    # Re-balance into 2 clean lines if slightly over
    half = len(clean) // 2
    split_pos = clean.find(" ", half)
    if split_pos == -1:
        split_pos = clean.rfind(" ", 0, half)
    if split_pos > 0:
        return [clean[:split_pos].strip(), clean[split_pos + 1 :].strip()]
    return lines[:2]


def write_srt(
    segments: list[dict[str, Any]],
    out_path: Path,
    text_field: str = "uzbek_text",
    lang_mode: str = "uzbek",
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    blocks: list[str] = []
    counter = 1
    for seg in segments:
        src_txt = (seg.get("source_text") or "").strip()
        uz_txt = (seg.get(text_field) or "").strip()

        if lang_mode == "source_only":
            txt = src_txt
            if not txt:
                continue
            wrapped = "\n".join(wrap_subtitle_lines(txt, max_chars=44))
        elif lang_mode == "bilingual":
            primary = uz_txt or src_txt
            if not primary:
                continue
            lines = wrap_subtitle_lines(primary, max_chars=44)
            if src_txt and src_txt != primary:
                lines.append(" ".join(src_txt.split())[:84])
            wrapped = "\n".join(lines)
        else:
            txt = uz_txt or src_txt
            if not txt:
                continue
            wrapped = "\n".join(wrap_subtitle_lines(txt, max_chars=44))

        start_s = format_srt_ts(float(seg["start_sec"]))
        end_s = format_srt_ts(max(float(seg["end_sec"]), float(seg["start_sec"]) + 0.4))
        blocks.append(f"{counter}\n{start_s} --> {end_s}\n{wrapped}\n")
        counter += 1
    out_path.write_text("\n".join(blocks), encoding="utf-8")
    return out_path


def write_ass(
    segments: list[dict[str, Any]],
    out_path: Path,
    style_key: str = "cinema_gold",
    play_res_x: int = 1920,
    play_res_y: int = 1080,
    text_field: str = "uzbek_text",
    lang_mode: str = "uzbek",
    font_size: int | None = None,
    position: str = "bottom",
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    st = SUBTITLE_STYLES.get(style_key, SUBTITLE_STYLES["cinema_gold"])
    main_fs = int(font_size) if font_size else int(st["fontsize"])
    sec_font_size = max(26, int(main_fs * 0.68))
    alignment = 8 if position == "top" else 2
    margin_v = int(st["margin_v"])

    header = f"""[Script Info]
Title: UzDub Studio 16:9 Subtitles
ScriptType: v4.00+
WrapStyle: 0
ScaledBorderAndShadow: yes
PlayResX: {play_res_x}
PlayResY: {play_res_y}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{st['font']},{main_fs},{st['primary']},{st['secondary']},{st['outline_color']},{st['back_color']},{st['bold']},0,0,0,100,100,0.4,0,{st['border_style']},{st['outline']},{st['shadow']},{alignment},70,70,{margin_v},1
Style: SourceSub,{st['font']},{sec_font_size},&H00D8DEE9,&H00FFFFFF,{st['outline_color']},{st['back_color']},0,0,0,0,100,100,0.2,0,{st['border_style']},{max(2.0, st['outline'] - 0.8)},1.2,{alignment},70,70,{max(20, margin_v - 34)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines: list[str] = [header]
    for seg in segments:
        src_txt = (seg.get("source_text") or "").strip().replace("{", "(").replace("}", ")")
        uz_txt = (seg.get(text_field) or "").strip().replace("{", "(").replace("}", ")")
        start_s = format_ass_ts(float(seg["start_sec"]))
        end_s = format_ass_ts(max(float(seg["end_sec"]), float(seg["start_sec"]) + 0.4))
        speaker = seg.get("speaker_id", "spk_0")

        if lang_mode == "source_only":
            if not src_txt:
                continue
            wrapped = r"\N".join(wrap_subtitle_lines(src_txt, max_chars=44))
            lines.append(f"Dialogue: 0,{start_s},{end_s},Default,{speaker},0,0,0,,{wrapped}")
        elif lang_mode == "bilingual":
            primary = uz_txt or src_txt
            if not primary:
                continue
            wrapped_uz = r"\N".join(wrap_subtitle_lines(primary, max_chars=44))
            if src_txt and src_txt != primary:
                combined = f"{wrapped_uz}\\N{{\\rSourceSub}}{' '.join(src_txt.split())[:84]}"
            else:
                combined = wrapped_uz
            lines.append(f"Dialogue: 0,{start_s},{end_s},Default,{speaker},0,0,0,,{combined}")
        else:
            txt = uz_txt or src_txt
            if not txt:
                continue
            wrapped = r"\N".join(wrap_subtitle_lines(txt, max_chars=44))
            lines.append(f"Dialogue: 0,{start_s},{end_s},Default,{speaker},0,0,0,,{wrapped}")

    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path
