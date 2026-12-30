from __future__ import annotations

import asyncio
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

LANG_TAG_MAP = {
    "zh": {"zh", "zho", "chi", "cmn", "yue", "chinese"},
    "en": {"en", "eng", "english"},
    "ru": {"ru", "rus", "russian"},
    "ko": {"ko", "kor", "korean"},
}

TEXT_SUB_CODECS = {"subrip", "srt", "ass", "ssa", "webvtt", "mov_text", "text"}


@dataclass
class SubtitleStreamInfo:
    stream_index: int
    codec_name: str
    language: str
    title: str


@dataclass
class MediaInfo:
    duration_sec: float
    width: int
    height: int
    fps: float
    audio_streams: int
    subtitle_streams: list[SubtitleStreamInfo] = field(default_factory=list)


async def run_ffmpeg(args: list[str], check: bool = True) -> tuple[int, str, str]:
    proc = await asyncio.create_subprocess_exec(
        *args,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout_b, stderr_b = await proc.communicate()
    stdout = stdout_b.decode("utf-8", errors="replace")
    stderr = stderr_b.decode("utf-8", errors="replace")
    if check and proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {' '.join(args[:8])}\n{stderr[-1200:]}")
    return proc.returncode or 0, stdout, stderr


async def probe_video(video_path: Path) -> MediaInfo:
    if not video_path.exists():
        raise FileNotFoundError(f"Video fayli topilmadi: {video_path}")

    _, stdout, _ = await run_ffmpeg(
        [
            "ffprobe",
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(video_path),
        ]
    )
    data = json.loads(stdout)
    fmt = data.get("format", {})
    duration = float(fmt.get("duration") or 0.0)

    width = 1920
    height = 1080
    fps = 24.0
    audio_streams = 0
    sub_streams: list[SubtitleStreamInfo] = []

    for st in data.get("streams", []):
        ctype = st.get("codec_type")
        if ctype == "video" and st.get("width"):
            width = int(st.get("width", 1920))
            height = int(st.get("height", 1080))
            r_fps = st.get("r_frame_rate", "24/1")
            try:
                num, den = r_fps.split("/")
                if float(den) > 0:
                    fps = round(float(num) / float(den), 3)
            except Exception:
                pass
            if duration <= 0 and st.get("duration"):
                duration = float(st["duration"])
        elif ctype == "audio":
            audio_streams += 1
        elif ctype == "subtitle":
            codec = (st.get("codec_name") or "").lower()
            if codec in TEXT_SUB_CODECS:
                tags = st.get("tags") or {}
                lang = (tags.get("language") or "und").lower()
                title = tags.get("title") or ""
                sub_streams.append(
                    SubtitleStreamInfo(
                        stream_index=int(st["index"]),
                        codec_name=codec,
                        language=lang,
                        title=title,
                    )
                )

    return MediaInfo(
        duration_sec=duration,
        width=width,
        height=height,
        fps=fps,
        audio_streams=audio_streams,
        subtitle_streams=sub_streams,
    )


def pick_matching_subtitle_stream(
    streams: list[SubtitleStreamInfo], source_language: str
) -> Optional[SubtitleStreamInfo]:
    if not streams:
        return None
    if source_language == "auto":
        # Prefer zh/ko/en/ru text subtitles if available
        for lang_key in ("en", "ru", "ko", "zh"):
            for st in streams:
                if st.language in LANG_TAG_MAP[lang_key]:
                    return st
        return streams[0]

    valid_tags = LANG_TAG_MAP.get(source_language, {source_language})
    for st in streams:
        if st.language in valid_tags:
            return st
    return None


async def extract_embedded_subtitle(
    video_path: Path, stream_index: int, out_srt: Path
) -> list[dict[str, Any]]:
    out_srt.parent.mkdir(parents=True, exist_ok=True)
    await run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-map",
            f"0:{stream_index}",
            "-c:s",
            "srt",
            str(out_srt),
        ]
    )
    return parse_srt_file(out_srt)


def _srt_time_to_sec(ts: str) -> float:
    ts = ts.strip().replace(",", ".")
    parts = ts.split(":")
    h = int(parts[0])
    m = int(parts[1])
    s = float(parts[2])
    return h * 3600.0 + m * 60.0 + s


def parse_srt_file(srt_path: Path) -> list[dict[str, Any]]:
    if not srt_path.exists():
        return []
    raw = srt_path.read_text(encoding="utf-8", errors="replace").lstrip("\ufeff")
    blocks = re.split(r"\r?\n\r?\n+", raw.strip())
    segments: list[dict[str, Any]] = []
    idx = 0
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 2:
            continue
        time_line_idx = 1 if "-->" in lines[1] else (0 if "-->" in lines[0] else -1)
        if time_line_idx < 0:
            continue
        m = re.match(
            r"(\d{1,2}:\d{2}:\d{2}[,\.]\d{1,3})\s*-->\s*(\d{1,2}:\d{2}:\d{2}[,\.]\d{1,3})",
            lines[time_line_idx],
        )
        if not m:
            continue
        start_sec = _srt_time_to_sec(m.group(1))
        end_sec = _srt_time_to_sec(m.group(2))
        if end_sec <= start_sec:
            continue
        text = " ".join(lines[time_line_idx + 1 :])
        # Remove ASS/HTML styling tags like {\an8}, <i>, <font ...>
        text = re.sub(r"\{\\[^}]+\}", "", text)
        text = re.sub(r"<[^>]+>", "", text)
        text = re.sub(r"\s+", " ", text).strip()
        if not text:
            continue
        segments.append(
            {
                "idx": idx,
                "start_sec": round(start_sec, 3),
                "end_sec": round(end_sec, 3),
                "source_text": text,
                "speaker_id": "spk_0",
            }
        )
        idx += 1
    return segments


async def extract_audio_tracks(
    video_path: Path, out_original_flac: Path, out_asr_wav: Path
) -> None:
    """
    Extracts two audio representations in a single FFmpeg pass:
    1) Lossless 48kHz stereo FLAC for high-quality mixing (much smaller than 2h WAV)
    2) 16kHz mono 16-bit PCM WAV for fast chunked ASR & speaker F0 pitch analysis
    """
    out_original_flac.parent.mkdir(parents=True, exist_ok=True)
    out_asr_wav.parent.mkdir(parents=True, exist_ok=True)
    await run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(video_path),
            "-map",
            "0:a:0",
            "-vn",
            "-ac",
            "2",
            "-ar",
            "48000",
            "-c:a",
            "flac",
            str(out_original_flac),
            "-map",
            "0:a:0",
            "-vn",
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            str(out_asr_wav),
        ]
    )


async def detect_silence_midpoints(wav_path: Path, noise_db: str = "-32dB", min_dur: float = 0.45) -> list[float]:
    _, _, stderr = await run_ffmpeg(
        [
            "ffmpeg",
            "-i",
            str(wav_path),
            "-af",
            f"silencedetect=noise={noise_db}:d={min_dur}",
            "-f",
            "null",
            "-",
        ],
        check=False,
    )
    midpoints: list[float] = []
    current_start: Optional[float] = None
    for line in stderr.splitlines():
        m_start = re.search(r"silence_start:\s*([0-9\.]+)", line)
        if m_start:
            current_start = float(m_start.group(1))
            continue
        m_end = re.search(r"silence_end:\s*([0-9\.]+)", line)
        if m_end and current_start is not None:
            end_val = float(m_end.group(1))
            midpoints.append(round((current_start + end_val) / 2.0, 3))
            current_start = None
    return midpoints


def compute_chunk_boundaries(
    duration_sec: float, target_chunk_sec: int, silence_midpoints: list[float]
) -> list[tuple[float, float]]:
    """
    Splits a 1-2 hour movie into silence-aligned chunks (default ~10 min) so
    dialogue is never cut mid-sentence and RAM stays low on 8GB machines.
    """
    if duration_sec <= 0:
        return []
    if duration_sec <= target_chunk_sec * 1.15:
        return [(0.0, round(duration_sec, 3))]

    boundaries: list[tuple[float, float]] = []
    cursor = 0.0
    search_window = min(60.0, target_chunk_sec * 0.25)

    while cursor < duration_sec - 1.0:
        ideal_end = cursor + target_chunk_sec
        if ideal_end >= duration_sec - 15.0:
            boundaries.append((round(cursor, 3), round(duration_sec, 3)))
            break

        # Find closest silence midpoint within [ideal_end - search_window, ideal_end + search_window]
        candidates = [
            pt for pt in silence_midpoints
            if (ideal_end - search_window) <= pt <= (ideal_end + search_window)
            and pt > cursor + 20.0
        ]
        if candidates:
            split_pt = min(candidates, key=lambda p: abs(p - ideal_end))
        else:
            split_pt = ideal_end

        boundaries.append((round(cursor, 3), round(split_pt, 3)))
        cursor = split_pt

    return boundaries


async def build_audio_chunks(
    asr_wav: Path, duration_sec: float, target_chunk_sec: int, chunks_dir: Path
) -> list[dict[str, Any]]:
    chunks_dir.mkdir(parents=True, exist_ok=True)
    midpoints = await detect_silence_midpoints(asr_wav)
    ranges = compute_chunk_boundaries(duration_sec, target_chunk_sec, midpoints)

    chunks: list[dict[str, Any]] = []
    for idx, (start_sec, end_sec) in enumerate(ranges):
        chunk_path = chunks_dir / f"chunk_{idx:03d}.wav"
        dur = max(0.1, end_sec - start_sec)
        if not chunk_path.exists():
            await run_ffmpeg(
                [
                    "ffmpeg",
                    "-y",
                    "-ss",
                    f"{start_sec:.3f}",
                    "-t",
                    f"{dur:.3f}",
                    "-i",
                    str(asr_wav),
                    "-c",
                    "copy",
                    str(chunk_path),
                ]
            )
        chunks.append(
            {
                "chunk_index": idx,
                "start_sec": start_sec,
                "end_sec": end_sec,
                "audio_path": str(chunk_path),
                "status": "pending",
            }
        )
    return chunks


def _escape_ffmpeg_filter_path(path: Path) -> str:
    s = str(path.resolve())
    return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")


async def mux_final_video(
    source_video: Path,
    dubbed_audio_wav: Path,
    ass_path: Optional[Path],
    srt_path: Optional[Path],
    output_path: Path,
    output_format: str = "mkv",
    subtitle_mode: str = "soft",
) -> Path:
    """
    Exports final 16:9 cinema/anime video:
    - 'soft': stream-copies video (-c:v copy) in seconds with ZERO quality loss,
      Dual-Audio (Track 1: Uzbek Dub, Track 2: Original), plus ASS/SRT soft-sub.
    - 'hard' / 'both': burns styled ASS subtitles into 16:9 video (fast H.264 crf 19).
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    is_mkv = output_format.lower() == "mkv"

    if subtitle_mode == "soft":
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(source_video),
            "-i",
            str(dubbed_audio_wav),
        ]
        sub_input_idx = None
        if is_mkv and ass_path and ass_path.exists():
            cmd.extend(["-i", str(ass_path)])
            sub_input_idx = 2
        elif srt_path and srt_path.exists():
            cmd.extend(["-i", str(srt_path)])
            sub_input_idx = 2

        cmd.extend(
            [
                "-map",
                "0:v:0",
                "-map",
                "1:a:0",
                "-map",
                "0:a:0?",
            ]
        )
        if sub_input_idx is not None:
            cmd.extend(["-map", f"{sub_input_idx}:0"])

        cmd.extend(
            [
                "-c:v",
                "copy",
                "-c:a:0",
                "aac",
                "-b:a:0",
                "192k",
                "-c:a:1",
                "aac",
                "-b:a:1",
                "160k",
                "-metadata:s:a:0",
                "language=uzb",
                "-metadata:s:a:0",
                "title=UzDub Studio (O'zbekcha)",
                "-disposition:a:0",
                "default",
                "-disposition:a:1",
                "0",
            ]
        )
        if sub_input_idx is not None:
            if is_mkv:
                cmd.extend(["-c:s", "ass" if (ass_path and ass_path.exists()) else "srt"])
            else:
                cmd.extend(["-c:s", "mov_text"])
            cmd.extend(
                [
                    "-metadata:s:s:0",
                    "language=uzb",
                    "-metadata:s:s:0",
                    "title=O'zbekcha subtitr",
                    "-disposition:s:0",
                    "default",
                ]
            )
        if not is_mkv:
            cmd.extend(["-movflags", "+faststart"])
        cmd.append(str(output_path))
        await run_ffmpeg(cmd)
        return output_path

    # Hardsub (or both = hardsub + softsub track in MKV)
    vf = ""
    if ass_path and ass_path.exists():
        vf = f"ass='{_escape_ffmpeg_filter_path(ass_path)}'"
    elif srt_path and srt_path.exists():
        vf = f"subtitles='{_escape_ffmpeg_filter_path(srt_path)}'"

    cmd = [
        "ffmpeg",
        "-y",
        "-i",
        str(source_video),
        "-i",
        str(dubbed_audio_wav),
    ]
    sub_idx = None
    if subtitle_mode == "both" and is_mkv and ass_path and ass_path.exists():
        cmd.extend(["-i", str(ass_path)])
        sub_idx = 2

    cmd.extend(["-map", "0:v:0", "-map", "1:a:0", "-map", "0:a:0?"])
    if sub_idx is not None:
        cmd.extend(["-map", f"{sub_idx}:0"])

    if vf:
        cmd.extend(["-vf", vf])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-c:a:0",
            "aac",
            "-b:a:0",
            "192k",
            "-c:a:1",
            "aac",
            "-b:a:1",
            "160k",
            "-metadata:s:a:0",
            "language=uzb",
            "-metadata:s:a:0",
            "title=UzDub Studio (O'zbekcha)",
            "-disposition:a:0",
            "default",
            "-disposition:a:1",
            "0",
        ]
    )
    if sub_idx is not None:
        cmd.extend(
            [
                "-c:s",
                "ass",
                "-metadata:s:s:0",
                "language=uzb",
                "-metadata:s:s:0",
                "title=O'zbekcha subtitr",
            ]
        )
    if not is_mkv:
        cmd.extend(["-movflags", "+faststart"])
    cmd.append(str(output_path))
    await run_ffmpeg(cmd)
    return output_path


async def mux_subtitle_only_video(
    source_video: Path,
    ass_path: Optional[Path],
    srt_path: Optional[Path],
    output_path: Path,
    output_format: str = "mkv",
    subtitle_mode: str = "soft",
    lang_code: str = "uzb",
    sub_title: str = "UzDub Studio Subtitr",
) -> Path:
    """
    Standalone subtitle video export: keeps original audio untouched (-c:a copy)
    and attaches styled ASS/SRT soft-sub (-c:v copy, instant) or burns hardsub.
    """
    output_path.parent.mkdir(parents=True, exist_ok=True)
    is_mkv = output_format.lower() == "mkv"

    if subtitle_mode == "soft":
        sub_file = ass_path if (is_mkv and ass_path and ass_path.exists()) else srt_path
        if not sub_file or not sub_file.exists():
            raise FileNotFoundError("Subtitr fayli topilmadi")
        cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(source_video),
            "-i",
            str(sub_file),
            "-map",
            "0:v:0",
            "-map",
            "0:a?",
            "-map",
            "1:0",
            "-c:v",
            "copy",
            "-c:a",
            "copy",
            "-c:s",
            ("ass" if (is_mkv and sub_file.suffix.lower() == ".ass") else ("srt" if is_mkv else "mov_text")),
            "-metadata:s:s:0",
            f"language={lang_code}",
            "-metadata:s:s:0",
            f"title={sub_title}",
            "-disposition:s:0",
            "default",
        ]
        if not is_mkv:
            cmd.extend(["-movflags", "+faststart"])
        cmd.append(str(output_path))
        await run_ffmpeg(cmd)
        return output_path

    # Hardsub (or both)
    vf = ""
    if ass_path and ass_path.exists():
        vf = f"ass='{_escape_ffmpeg_filter_path(ass_path)}'"
    elif srt_path and srt_path.exists():
        vf = f"subtitles='{_escape_ffmpeg_filter_path(srt_path)}'"

    cmd = ["ffmpeg", "-y", "-i", str(source_video)]
    sub_idx = None
    if subtitle_mode == "both" and is_mkv and ass_path and ass_path.exists():
        cmd.extend(["-i", str(ass_path)])
        sub_idx = 1

    cmd.extend(["-map", "0:v:0", "-map", "0:a?"])
    if sub_idx is not None:
        cmd.extend(["-map", f"{sub_idx}:0"])
    if vf:
        cmd.extend(["-vf", vf])

    cmd.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "19",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "copy",
        ]
    )
    if sub_idx is not None:
        cmd.extend(
            [
                "-c:s",
                "ass",
                "-metadata:s:s:0",
                f"language={lang_code}",
                "-metadata:s:s:0",
                f"title={sub_title}",
            ]
        )
    if not is_mkv:
        cmd.extend(["-movflags", "+faststart"])
    cmd.append(str(output_path))
    await run_ffmpeg(cmd)
    return output_path
