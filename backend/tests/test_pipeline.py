from __future__ import annotations

import math
import wave
from pathlib import Path

import numpy as np
import pytest

from app import db
from app.pipeline.media import compute_chunk_boundaries, parse_srt_file
from app.pipeline.mixer import _assemble_dub_track_streaming_sync
from app.pipeline.speaker import classify_speakers_for_segments, estimate_pitch_and_energy
from app.pipeline.subtitles import format_ass_ts, format_srt_ts, wrap_subtitle_lines, write_ass, write_srt
from app.pipeline.translator import apply_glossary_post, apply_glossary_pre, polish_translated_text, polish_uzbek_text


def _write_sine_wav(path: Path, freq_hz: float, duration_sec: float = 1.5, sr: int = 16000, channels: int = 1) -> None:
    t = np.linspace(0, duration_sec, int(sr * duration_sec), endpoint=False)
    sig = (0.4 * np.sin(2 * math.pi * freq_hz * t) * 32767.0).astype(np.int16)
    if channels == 2:
        sig = np.column_stack([sig, sig]).reshape(-1)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(channels)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(sig.tobytes())


def test_chunk_boundaries_for_two_hour_movie():
    # Simulate a 2-hour (7200s) movie with silence points near every 10 minutes
    silences = [598.5, 1203.2, 1795.0, 2401.1, 3005.0, 3592.4, 4200.0, 4802.0, 5399.0, 6004.0, 6601.5]
    bounds = compute_chunk_boundaries(7200.0, 600, silences)
    assert len(bounds) == 12
    assert bounds[0][0] == 0.0
    assert bounds[0][1] == 598.5  # Snapped to natural silence!
    assert bounds[-1][1] == 7200.0
    # Ensure strict continuity with zero gaps
    for prev, nxt in zip(bounds, bounds[1:]):
        assert prev[1] == nxt[0]


def test_subtitles_srt_and_ass_generation(tmp_path: Path):
    segs = [
        {"start_sec": 1.25, "end_sec": 4.5, "speaker_id": "spk_hero_male", "uzbek_text": "Salom do‘stim! Bugun buyuk sarguzasht boshlanmoqda va biz hech qachon ortga qaytmaymiz."},
        {"start_sec": 5.0, "end_sec": 7.2, "speaker_id": "spk_hero_female", "uzbek_text": "Men ham sen bilan boraman!"},
    ]
    srt = write_srt(segs, tmp_path / "out.srt")
    ass = write_ass(segs, tmp_path / "out.ass", style_key="cinema_gold")

    assert srt.exists()
    assert ass.exists()
    parsed = parse_srt_file(srt)
    assert len(parsed) == 2
    assert "Salom" in parsed[0]["source_text"]
    assert "Dialogue: 0,0:00:01.25,0:00:04.50,Default,spk_hero_male" in ass.read_text(encoding="utf-8")
    assert format_srt_ts(3661.5) == "01:01:01,500"
    assert format_ass_ts(3661.5) == "1:01:01.50"
    assert len(wrap_subtitle_lines(segs[0]["uzbek_text"], max_chars=44)) == 2


def test_bilingual_and_source_only_subtitles(tmp_path: Path):
    segs = [
        {
            "start_sec": 0.5,
            "end_sec": 3.0,
            "speaker_id": "spk_0",
            "source_text": "The great journey begins tonight!",
            "uzbek_text": "Buyuk sayohat bugun kechqurun boshlanadi!",
        }
    ]
    bi_ass = write_ass(segs, tmp_path / "bi.ass", style_key="anime_clean", lang_mode="bilingual")
    bi_srt = write_srt(segs, tmp_path / "bi.srt", lang_mode="bilingual")
    src_srt = write_srt(segs, tmp_path / "src.srt", lang_mode="source_only")

    ass_content = bi_ass.read_text(encoding="utf-8")
    assert "Buyuk sayohat" in ass_content
    assert r"{\rSourceSub}The great journey begins tonight!" in ass_content

    # Verify top position (Alignment=8) and custom font size (64)
    top_ass = write_ass(
        segs,
        tmp_path / "top.ass",
        style_key="cinema_gold",
        lang_mode="translated",
        font_size=64,
        position="top",
    )
    top_content = top_ass.read_text(encoding="utf-8")
    assert "Style: Default,DejaVu Sans,64," in top_content
    assert ",8,70,70," in top_content

    # English apostrophes must NOT be converted into Uzbek curly o‘
    assert polish_translated_text("Don&#39;t stop, it&#39;s going great!", target_language="en") == "Don't stop, it's going great!"

    srt_content = bi_srt.read_text(encoding="utf-8")
    assert "Buyuk sayohat" in srt_content and "The great journey begins tonight!" in srt_content
    assert "Buyuk sayohat" not in src_srt.read_text(encoding="utf-8")


@pytest.mark.asyncio
async def test_mux_subtitle_only_video_real_ffmpeg(tmp_path: Path):
    from app.pipeline.media import mux_subtitle_only_video, probe_video, run_ffmpeg

    src_mp4 = tmp_path / "nosub.mp4"
    await run_ffmpeg(
        [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=black:s=640x360:d=3:r=24",
            "-f",
            "lavfi",
            "-i",
            "sine=frequency=220:duration=3",
            "-c:v",
            "libx264",
            "-preset",
            "ultrafast",
            "-c:a",
            "aac",
            str(src_mp4),
        ]
    )
    segs = [
        {"start_sec": 0.2, "end_sec": 2.5, "speaker_id": "spk_0", "source_text": "Hello", "uzbek_text": "Salom dunyo!"}
    ]
    ass_p = write_ass(segs, tmp_path / "uz.ass", lang_mode="bilingual")
    srt_p = write_srt(segs, tmp_path / "uz.srt", lang_mode="bilingual")
    out_mkv = tmp_path / "subtitled.mkv"

    await mux_subtitle_only_video(src_mp4, ass_p, srt_p, out_mkv, output_format="mkv", subtitle_mode="soft")
    info = await probe_video(out_mkv)
    assert info.width == 640 and info.height == 360
    assert info.audio_streams == 1
    assert len(info.subtitle_streams) == 1
    assert info.subtitle_streams[0].codec_name == "ass"


def test_glossary_and_uzbek_polish():
    glossary = [{"source_term": "Naruto", "uzbek_term": "Naruto"}, {"source_term": "Hokage", "uzbek_term": "Xokage"}]
    pre, ph = apply_glossary_pre("Naruto wants to become Hokage!", glossary)
    assert "XZTERM0ZX" in pre and "XZTERM1ZX" in pre
    restored = apply_glossary_post(f"{pre.replace('wants to become', 'bo‘lmoqchi')}", ph)
    assert "Naruto" in restored and "Xokage" in restored
    assert polish_uzbek_text("O'zbekiston , go'zal  yurt ! do&#39;stim") == "O‘zbekiston, go‘zal yurt! do‘stim"


def test_speaker_pitch_classifier(tmp_path: Path):
    # Create a 4-second WAV: 0-2s deep male (105Hz), 2-4s bright female (255Hz)
    sr = 16000
    t = np.linspace(0, 2.0, sr * 2, endpoint=False)
    male = (0.4 * np.sin(2 * math.pi * 105.0 * t) * 32767).astype(np.int16)
    female = (0.4 * np.sin(2 * math.pi * 255.0 * t) * 32767).astype(np.int16)
    full = np.concatenate([male, female])
    wav_path = tmp_path / "dialog.wav"
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(full.tobytes())

    f0_m, _ = estimate_pitch_and_energy(male, sr)
    f0_f, _ = estimate_pitch_and_energy(female, sr)
    assert 95 <= f0_m <= 115
    assert 240 <= f0_f <= 270

    segs = [
        {"idx": 0, "start_sec": 0.1, "end_sec": 1.9, "source_text": "Hello"},
        {"idx": 1, "start_sec": 2.1, "end_sec": 3.9, "source_text": "Hi!"},
    ]
    out_segs, speakers = classify_speakers_for_segments(wav_path, segs, dub_mode="multi_speaker")
    assert out_segs[0]["speaker_id"] == "spk_baritone"
    assert out_segs[1]["speaker_id"] == "spk_anime_girl"
    assert len(speakers) == 2


def test_streaming_dub_track_assembly(tmp_path: Path):
    s1 = tmp_path / "s1.wav"
    s2 = tmp_path / "s2.wav"
    _write_sine_wav(s1, 220.0, duration_sec=0.8, sr=48000, channels=2)
    _write_sine_wav(s2, 440.0, duration_sec=0.8, sr=48000, channels=2)

    out_dub = tmp_path / "dub_track.wav"
    _assemble_dub_track_streaming_sync(
        [
            {"start_sec": 0.5, "audio_path": str(s1)},
            {"start_sec": 2.0, "audio_path": str(s2)},
        ],
        total_duration_sec=4.0,
        out_dub_wav=out_dub,
    )
    assert out_dub.exists()
    with wave.open(str(out_dub), "rb") as wf:
        assert wf.getframerate() == 48000
        assert wf.getnchannels() == 2
        assert wf.getnframes() >= 48000 * 4


@pytest.mark.asyncio
async def test_sqlite_checkpoint_resume(tmp_path: Path):
    db_file = tmp_path / "test.db"
    await db.init_db(db_file)
    await db.create_job_record(
        {
            "id": "job123",
            "title": "Test Anime",
            "source_path": "/tmp/test.mkv",
            "status": "queued",
        },
        db_path=db_file,
    )
    await db.upsert_chunks(
        "job123",
        [
            {"chunk_index": 0, "start_sec": 0.0, "end_sec": 600.0, "status": "done"},
            {"chunk_index": 1, "start_sec": 600.0, "end_sec": 1200.0, "status": "pending"},
        ],
        db_path=db_file,
    )
    chunks = await db.get_chunks("job123", db_path=db_file)
    assert len(chunks) == 2
    assert chunks[0]["status"] == "done"
    assert chunks[1]["status"] == "pending"
