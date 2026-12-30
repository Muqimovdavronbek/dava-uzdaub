from __future__ import annotations

import asyncio
import math
import wave
from pathlib import Path
from typing import Any

import numpy as np

from app.pipeline.media import run_ffmpeg

SAMPLE_RATE = 48000
CHANNELS = 2
BLOCK_SECONDS = 30  # ~11 MB RAM buffer even for a 2-3 hour movie!


def _assemble_dub_track_streaming_sync(
    segments: list[dict[str, Any]],
    total_duration_sec: float,
    out_dub_wav: Path,
) -> Path:
    """
    Memory-safe streaming timeline assembler for 1-2+ hour movies on 8GB RAM laptops.
    Writes a 48kHz stereo 16-bit WAV in 30-second RAM blocks, placing every Uzbek
    dubbed segment at its exact timestamp with smooth 15ms fade-in/out and soft
    overlap protection.
    """
    out_dub_wav.parent.mkdir(parents=True, exist_ok=True)
    total_frames = max(SAMPLE_RATE, int(math.ceil(total_duration_sec * SAMPLE_RATE)))
    block_frames = SAMPLE_RATE * BLOCK_SECONDS

    # Prepare segment metadata sorted by start frame; prevent severe overlaps
    placed: list[dict[str, Any]] = []
    prev_end_frame = 0
    for seg in sorted(segments, key=lambda s: float(s["start_sec"])):
        ap = Path(seg.get("audio_path") or "")
        if not ap.exists() or ap.stat().st_size <= 44:
            continue
        with wave.open(str(ap), "rb") as wf:
            n_frames = wf.getnframes()
        if n_frames <= 0:
            continue

        start_frame = int(max(0.0, float(seg["start_sec"])) * SAMPLE_RATE)
        # Allow tiny 80ms natural breath overlap, otherwise nudge slightly forward
        if start_frame < prev_end_frame - int(0.08 * SAMPLE_RATE):
            start_frame = prev_end_frame - int(0.04 * SAMPLE_RATE)
        start_frame = max(0, start_frame)
        end_frame = start_frame + n_frames
        if end_frame > total_frames:
            total_frames = end_frame
        placed.append(
            {
                "path": ap,
                "start_frame": start_frame,
                "end_frame": end_frame,
                "n_frames": n_frames,
            }
        )
        prev_end_frame = end_frame

    fade_len = int(0.015 * SAMPLE_RATE)  # 15ms anti-click fade

    with wave.open(str(out_dub_wav), "wb") as out_wf:
        out_wf.setnchannels(CHANNELS)
        out_wf.setsampwidth(2)
        out_wf.setframerate(SAMPLE_RATE)

        for block_start in range(0, total_frames, block_frames):
            block_end = min(total_frames, block_start + block_frames)
            cur_len = block_end - block_start
            buf = np.zeros((cur_len, CHANNELS), dtype=np.float32)

            for item in placed:
                if item["end_frame"] <= block_start or item["start_frame"] >= block_end:
                    continue
                ov_start = max(block_start, item["start_frame"])
                ov_end = min(block_end, item["end_frame"])
                seg_offset = ov_start - item["start_frame"]
                read_len = ov_end - ov_start
                if read_len <= 0:
                    continue

                with wave.open(str(item["path"]), "rb") as sf:
                    sf.setpos(seg_offset)
                    raw = sf.readframes(read_len)
                    n_ch = sf.getnchannels()
                data = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                if n_ch == 1:
                    data = np.repeat(data[:, None], 2, axis=1)
                else:
                    data = data.reshape(-1, n_ch)[:, :2]

                actual_len = data.shape[0]
                if actual_len == 0:
                    continue

                # Apply smooth fade at segment boundaries
                if seg_offset < fade_len:
                    f_end = min(actual_len, fade_len - seg_offset)
                    ramp = np.linspace(seg_offset / fade_len, (seg_offset + f_end) / fade_len, f_end, dtype=np.float32)
                    data[:f_end] *= ramp[:, None]
                seg_tail_start = item["n_frames"] - fade_len
                if seg_offset + actual_len > seg_tail_start and fade_len > 0:
                    t_start = max(0, seg_tail_start - seg_offset)
                    t_count = actual_len - t_start
                    if t_count > 0:
                        rem_start = (item["n_frames"] - (seg_offset + t_start)) / fade_len
                        rem_end = (item["n_frames"] - (seg_offset + actual_len)) / fade_len
                        ramp = np.linspace(max(0.0, rem_start), max(0.0, rem_end), t_count, dtype=np.float32)
                        data[t_start:] *= ramp[:, None]

                dst_s = ov_start - block_start
                buf[dst_s : dst_s + actual_len] += data

            # Soft-clip limiter in float space before writing 16-bit PCM
            buf = np.tanh(buf * 0.95) / math.tanh(0.95)
            pcm = np.clip(buf * 32767.0, -32768, 32767).astype(np.int16)
            out_wf.writeframes(pcm.tobytes())

    return out_dub_wav


async def mix_cinema_audio(
    original_audio_path: Path,
    segments: list[dict[str, Any]],
    total_duration_sec: float,
    dub_only_wav: Path,
    final_mix_wav: Path,
    ducking_level: float = 0.22,
) -> Path:
    """
    1. Builds exact-timestamp Uzbek dub track via streaming 30s buffers (low RAM).
    2. Mixes original BGM/SFX with Uzbek dubbing using FFmpeg sidechaincompress
       so original music & explosions stay rich while dialogue ducks smoothly!
    """
    await asyncio.to_thread(
        _assemble_dub_track_streaming_sync,
        segments,
        total_duration_sec,
        dub_only_wav,
    )

    final_mix_wav.parent.mkdir(parents=True, exist_ok=True)
    # Ratio & threshold tuned for natural cinema voiceover ducking
    bg_gain = max(0.05, min(0.85, float(ducking_level)))
    # Higher ducking_level means louder background; sidechain reduces original during Uzbek speech
    sc_ratio = 8.0 if bg_gain <= 0.25 else (4.5 if bg_gain <= 0.45 else 2.5)
    sc_thresh = 0.015

    filter_complex = (
        f"[1:a]asplit=2[dub_sc][dub_main];"
        f"[0:a]volume=0.88[orig_pre];"
        f"[orig_pre][dub_sc]sidechaincompress="
        f"threshold={sc_thresh}:ratio={sc_ratio}:attack=120:release=420:makeup=1[orig_ducked];"
        f"[orig_ducked]volume={min(1.0, bg_gain + 0.48):.2f}[bg_ready];"
        f"[dub_main]volume=1.18[dub_ready];"
        f"[bg_ready][dub_ready]amix=inputs=2:duration=longest:dropout_transition=2:normalize=0,"
        f"alimiter=limit=0.95:level=disabled[mixout]"
    )

    await run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-i",
            str(original_audio_path),
            "-i",
            str(dub_only_wav),
            "-filter_complex",
            filter_complex,
            "-map",
            "[mixout]",
            "-ar",
            "48000",
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(final_mix_wav),
        ]
    )
    return final_mix_wav
