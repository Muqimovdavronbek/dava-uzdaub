from __future__ import annotations

import shutil
import uuid
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import FileResponse

from app import db
from app.config import JOBS_DIR, UPLOADS_DIR, load_settings
from app.models import (
    CreateJobRequest,
    CreateSubtitleJobRequest,
    GlossaryItem,
    SegmentUpdate,
    SpeakerUpdate,
    SubtitleSettingsUpdate,
    UpgradeToDubbingRequest,
)
from app.pipeline.orchestrator import job_manager
from app.pipeline.tts import synthesize_line

router = APIRouter(prefix="/api/jobs", tags=["jobs"])

VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".webm", ".m4v", ".ts", ".flv"}


@router.get("/browse-local")
async def browse_local_videos(
    directory: str = Query(default=str(Path.home() / "Videos")),
) -> dict[str, Any]:
    """
    Allows picking 1-2 hour movie/anime files directly from disk without copying
    gigabytes over HTTP.
    """
    target = Path(directory).expanduser()
    if not target.exists() or not target.is_dir():
        target = Path.home()

    dirs: list[dict[str, str]] = []
    files: list[dict[str, Any]] = []
    try:
        for entry in sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            if entry.name.startswith("."):
                continue
            if entry.is_dir():
                dirs.append({"name": entry.name, "path": str(entry)})
            elif entry.is_file() and entry.suffix.lower() in VIDEO_EXTS:
                size_mb = round(entry.stat().st_size / (1024 * 1024), 1)
                files.append({"name": entry.name, "path": str(entry), "size_mb": size_mb})
    except PermissionError:
        pass

    return {
        "current_dir": str(target),
        "parent_dir": str(target.parent) if target.parent != target else str(target),
        "directories": dirs[:60],
        "videos": files[:100],
    }


@router.post("/upload")
async def upload_video(file: UploadFile = File(...)) -> dict[str, Any]:
    """
    Streaming 1MB-chunked upload so large 1-2 hour videos never exhaust 8GB RAM.
    """
    if not file.filename:
        raise HTTPException(status_code=400, detail="Fayl nomi ko‘rsatilmagan")

    suffix = Path(file.filename).suffix.lower() or ".mp4"
    if suffix not in VIDEO_EXTS:
        raise HTTPException(status_code=400, detail=f"Qo‘llab-quvvatlanmaydigan format: {suffix}")

    safe_stem = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in Path(file.filename).stem)[:60]
    unique_name = f"{safe_stem}_{uuid.uuid4().hex[:8]}{suffix}"
    dest = UPLOADS_DIR / unique_name

    total_bytes = 0
    with dest.open("wb") as out:
        while True:
            chunk = await file.read(1024 * 1024)
            if not chunk:
                break
            out.write(chunk)
            total_bytes += len(chunk)

    return {
        "filename": file.filename,
        "source_path": str(dest),
        "size_mb": round(total_bytes / (1024 * 1024), 2),
    }


@router.get("")
async def list_all_jobs() -> list[dict[str, Any]]:
    jobs = await db.list_jobs()
    for j in jobs:
        j["is_running"] = job_manager.is_running(j["id"])
    return jobs


@router.post("")
async def create_and_start_job(req: CreateJobRequest) -> dict[str, Any]:
    src = Path(req.source_path).expanduser()
    if not src.exists() or not src.is_file():
        raise HTTPException(status_code=400, detail=f"Video fayli topilmadi: {req.source_path}")

    job_id = uuid.uuid4().hex[:12]
    title = (req.title or src.stem).strip() or f"Video_{job_id}"

    record = {
        "id": job_id,
        "title": title,
        "source_path": str(src.resolve()),
        "source_language": req.source_language,
        "detected_language": "",
        "dub_mode": req.dub_mode,
        "engine_mode": req.engine_mode,
        "narrator_preset": req.narrator_preset,
        "subtitle_style": req.subtitle_style,
        "subtitle_mode": req.subtitle_mode,
        "output_format": req.output_format,
        "ducking_level": req.ducking_level,
        "use_embedded_subtitles": 1 if req.use_embedded_subtitles else 0,
        "whisper_model": req.whisper_model,
        "chunk_duration_sec": req.chunk_duration_sec,
        "status": "queued",
        "stage_message": "Loyiha yaratildi — ishga tushirilmoqda...",
        "progress": 0.0,
    }
    await db.create_job_record(record)
    if req.glossary:
        await db.set_glossary(job_id, req.glossary)

    job_manager.start_job(job_id, rerender_only=False)
    created = await db.get_job(job_id)
    assert created is not None
    return created


@router.post("/subtitle")
async def create_and_start_subtitle_job(req: CreateSubtitleJobRequest) -> dict[str, Any]:
    """
    Standalone Auto-Subtitle Generator: creates timed Uzbek, Bilingual, or Source
    subtitles (ASS + SRT, plus optional soft/hardsub 16:9 video) directly from video
    audio even when the video has NO subtitles at all.
    """
    src = Path(req.source_path).expanduser()
    if not src.exists() or not src.is_file():
        raise HTTPException(status_code=400, detail=f"Video fayli topilmadi: {req.source_path}")

    job_id = uuid.uuid4().hex[:12]
    title = (req.title or src.stem).strip() or f"Subtitle_{job_id}"

    record = {
        "id": job_id,
        "title": title,
        "source_path": str(src.resolve()),
        "source_language": req.source_language,
        "detected_language": "",
        "task_type": "subtitle_only",
        "subtitle_lang_mode": req.subtitle_lang_mode,
        "subtitle_target_language": req.subtitle_target_language,
        "subtitle_font_size": req.subtitle_font_size,
        "subtitle_position": req.subtitle_position,
        "dub_mode": "multi_speaker",
        "engine_mode": req.engine_mode,
        "narrator_preset": "cinema_baritone",
        "subtitle_style": req.subtitle_style,
        "subtitle_mode": req.subtitle_mode,
        "output_format": req.output_format,
        "ducking_level": 0.22,
        "use_embedded_subtitles": 0,  # Always generate fresh subtitles from audio!
        "whisper_model": req.whisper_model,
        "chunk_duration_sec": req.chunk_duration_sec,
        "status": "queued",
        "stage_message": "Subtitr yaratish navbatga qo‘shildi...",
        "progress": 0.0,
    }
    await db.create_job_record(record)
    if req.glossary:
        await db.set_glossary(job_id, req.glossary)

    job_manager.start_job(job_id, rerender_only=False)
    created = await db.get_job(job_id)
    assert created is not None
    return created


@router.patch("/{job_id}/subtitle-settings")
async def update_subtitle_settings(job_id: str, body: SubtitleSettingsUpdate) -> dict[str, Any]:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    fields = {k: v for k, v in body.model_dump().items() if v is not None}
    if fields:
        await db.update_job(job_id, **fields)
    updated = await db.get_job(job_id)
    assert updated is not None
    return updated


@router.post("/{job_id}/upgrade-to-dubbing")
async def upgrade_subtitle_job_to_dubbing(
    job_id: str, req: UpgradeToDubbingRequest
) -> dict[str, Any]:
    """
    Promotes a completed/edited subtitle-only job into full Uzbek voice dubbing,
    reusing all existing ASR lines (and Uzbek translations if target was already 'uz').
    """
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")

    # If the subtitle job was generated in a non-Uzbek language (e.g. zh->en),
    # clear translated text so the dubbing pipeline automatically translates into Uzbek.
    if (job.get("subtitle_target_language") or "uz") != "uz" or job.get("subtitle_lang_mode") == "source_only":
        segs = await db.get_segments(job_id)
        for s in segs:
            await db.update_segment(int(s["id"]), uzbek_text="", status="transcribed")

    await db.update_job(
        job_id,
        task_type="dubbing",
        subtitle_target_language="uz",
        dub_mode=req.dub_mode,
        narrator_preset=req.narrator_preset,
        ducking_level=req.ducking_level,
        subtitle_mode=req.subtitle_mode,
        output_format=req.output_format,
        status="queued",
        stage_message="O‘zbekcha dublyaj bosqichiga o‘tkazilmoqda...",
    )
    job_manager.start_job(job_id, rerender_only=False)
    updated = await db.get_job(job_id)
    assert updated is not None
    return updated


@router.get("/{job_id}")
async def get_job_details(job_id: str) -> dict[str, Any]:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    speakers = await db.get_speakers(job_id)
    chunks = await db.get_chunks(job_id)
    glossary = await db.get_glossary(job_id)
    segments = await db.get_segments(job_id)
    return {
        **job,
        "is_running": job_manager.is_running(job_id),
        "speakers": speakers,
        "chunks": chunks,
        "glossary": glossary,
        "segment_count": len(segments),
    }


@router.get("/{job_id}/segments")
async def get_job_segments(job_id: str) -> list[dict[str, Any]]:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    return await db.get_segments(job_id)


@router.patch("/{job_id}/segments/{seg_id}")
async def patch_segment(job_id: str, seg_id: int, body: SegmentUpdate) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    needs_resynth = False
    if body.uzbek_text is not None:
        fields["uzbek_text"] = body.uzbek_text.strip()
        needs_resynth = True
    if body.speaker_id is not None:
        fields["speaker_id"] = body.speaker_id
        needs_resynth = True
    if body.emotion is not None:
        fields["emotion"] = body.emotion
        needs_resynth = True
    if body.start is not None:
        fields["start_sec"] = body.start
    if body.end is not None:
        fields["end_sec"] = body.end
    if needs_resynth:
        fields["status"] = "edited"

    updated = await db.update_segment(seg_id, **fields)
    if not updated or updated["job_id"] != job_id:
        raise HTTPException(status_code=404, detail="Segment topilmadi")
    return updated


@router.post("/{job_id}/segments/{seg_id}/preview")
async def preview_segment_audio(job_id: str, seg_id: int) -> FileResponse:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    segments = await db.get_segments(job_id)
    seg = next((s for s in segments if int(s["id"]) == seg_id), None)
    if not seg:
        raise HTTPException(status_code=404, detail="Segment topilmadi")
    if not (seg.get("uzbek_text") or "").strip():
        raise HTTPException(status_code=400, detail="O‘zbekcha matn bo‘sh")

    speakers = await db.get_speakers(job_id)
    sp_map = {sp["speaker_id"]: sp for sp in speakers}
    sp = sp_map.get(seg["speaker_id"], {})
    preset_id = sp.get("voice_preset") or job["narrator_preset"]
    settings = load_settings()

    out_wav = JOBS_DIR / job_id / "tts" / f"seg_{seg_id:06d}.wav"
    slot_dur = max(0.5, float(seg["end_sec"]) - float(seg["start_sec"]))

    await synthesize_line(
        text=seg["uzbek_text"],
        out_wav_path=out_wav,
        preset_id=preset_id,
        emotion=seg.get("emotion") or "neutral",
        target_duration_sec=slot_dur,
        engine_mode=job["engine_mode"],
        gemini_api_key=settings.gemini_api_key,
        custom_voice_id=sp.get("custom_voice_id") or "",
    )
    await db.update_segment(seg_id, audio_path=str(out_wav), status="synthesized")
    return FileResponse(out_wav, media_type="audio/wav", filename=out_wav.name)


@router.patch("/{job_id}/speakers/{speaker_id}")
async def patch_speaker(job_id: str, speaker_id: str, body: SpeakerUpdate) -> dict[str, Any]:
    fields: dict[str, Any] = {}
    if body.label is not None:
        fields["label"] = body.label.strip()
    if body.voice_preset is not None:
        fields["voice_preset"] = body.voice_preset
    if body.gender is not None:
        fields["gender"] = body.gender

    updated = await db.update_speaker(job_id, speaker_id, **fields)
    if not updated:
        raise HTTPException(status_code=404, detail="Qahramon topilmadi")

    # If voice preset changed, mark this speaker's segments for fast re-synthesis on rerender
    if body.voice_preset is not None:
        segs = await db.get_segments(job_id)
        for s in segs:
            if s["speaker_id"] == speaker_id:
                await db.update_segment(int(s["id"]), status="edited")
    return updated


@router.put("/{job_id}/glossary")
async def update_job_glossary(job_id: str, items: list[GlossaryItem]) -> list[dict[str, Any]]:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    await db.set_glossary(job_id, [it.model_dump() for it in items])
    return await db.get_glossary(job_id)


@router.post("/{job_id}/pause")
async def pause_job(job_id: str) -> dict[str, str]:
    job_manager.request_pause(job_id)
    return {"status": "pausing"}


@router.post("/{job_id}/resume")
async def resume_job(job_id: str) -> dict[str, str]:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    job_manager.start_job(job_id, rerender_only=False)
    return {"status": "resumed"}


@router.post("/{job_id}/rerender")
async def rerender_job(job_id: str) -> dict[str, str]:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")
    job_manager.start_job(job_id, rerender_only=True)
    return {"status": "rerendering"}


@router.delete("/{job_id}")
async def delete_job(job_id: str) -> dict[str, str]:
    job_manager.request_pause(job_id)
    await db.delete_job_record(job_id)
    job_dir = JOBS_DIR / job_id
    if job_dir.exists():
        shutil.rmtree(job_dir, ignore_errors=True)
    return {"status": "deleted"}


@router.get("/{job_id}/download/{kind}")
async def download_output(job_id: str, kind: str) -> FileResponse:
    job = await db.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Loyiha topilmadi")

    field_map = {
        "video": ("output_video_path", "video/x-matroska" if job["output_format"] == "mkv" else "video/mp4"),
        "source": ("source_path", "video/mp4"),
        "srt": ("output_srt_path", "application/x-subrip"),
        "ass": ("output_ass_path", "text/plain; charset=utf-8"),
        "audio": ("output_audio_path", "audio/wav"),
    }
    if kind not in field_map:
        raise HTTPException(status_code=400, detail="Noto‘g‘ri fayl turi")

    col, mime = field_map[kind]
    p = Path(job.get(col) or "")
    if not p.exists() or not p.is_file():
        raise HTTPException(status_code=404, detail="Fayl hali tayyor emas")

    return FileResponse(p, media_type=mime, filename=p.name)
