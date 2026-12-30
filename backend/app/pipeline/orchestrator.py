from __future__ import annotations

import asyncio
import logging
from pathlib import Path
from typing import Any, Callable, Coroutine

from app import db
from app.config import JOBS_DIR, load_settings
from app.pipeline.asr import transcribe_chunk
from app.pipeline.media import (
    build_audio_chunks,
    extract_audio_tracks,
    extract_embedded_subtitle,
    mux_final_video,
    mux_subtitle_only_video,
    pick_matching_subtitle_stream,
    probe_video,
)
from app.pipeline.mixer import mix_cinema_audio
from app.pipeline.speaker import classify_speakers_for_segments
from app.pipeline.subtitles import write_ass, write_srt
from app.pipeline.translator import translate_segments
from app.pipeline.tts import synthesize_line

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[str, dict[str, Any]], Coroutine[Any, Any, None]]


class JobManager:
    """
    Manages background resumable dubbing jobs and live WebSocket progress broadcasts.
    Supports Pause / Resume at chunk and segment checkpoints for 1-2 hour movies.
    """

    def __init__(self) -> None:
        self._tasks: dict[str, asyncio.Task] = {}
        self._pause_flags: dict[str, asyncio.Event] = {}
        self._listeners: dict[str, set[asyncio.Queue]] = {}

    def subscribe(self, job_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        self._listeners.setdefault(job_id, set()).add(q)
        return q

    def unsubscribe(self, job_id: str, q: asyncio.Queue) -> None:
        if job_id in self._listeners:
            self._listeners[job_id].discard(q)

    async def broadcast(self, job_id: str, payload: dict[str, Any]) -> None:
        for q in list(self._listeners.get(job_id, ())):
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass

    def is_running(self, job_id: str) -> bool:
        t = self._tasks.get(job_id)
        return t is not None and not t.done()

    def request_pause(self, job_id: str) -> None:
        ev = self._pause_flags.get(job_id)
        if ev:
            ev.set()

    def start_job(self, job_id: str, rerender_only: bool = False) -> None:
        if self.is_running(job_id):
            return
        pause_ev = asyncio.Event()
        self._pause_flags[job_id] = pause_ev
        coro = (
            self._run_rerender(job_id, pause_ev)
            if rerender_only
            else self._run_full_pipeline(job_id, pause_ev)
        )
        task = asyncio.create_task(coro)
        self._tasks[job_id] = task

    async def _set_stage(
        self,
        job_id: str,
        status: str,
        progress: float,
        stage_message: str,
        **extra: Any,
    ) -> None:
        await db.update_job(
            job_id,
            status=status,
            progress=round(progress, 1),
            stage_message=stage_message,
            **extra,
        )
        await self.broadcast(
            job_id,
            {
                "job_id": job_id,
                "status": status,
                "progress": round(progress, 1),
                "stage_message": stage_message,
                **extra,
            },
        )

    async def _check_paused(self, job_id: str, pause_ev: asyncio.Event) -> bool:
        if pause_ev.is_set():
            job = await db.get_job(job_id)
            prog = float(job["progress"]) if job else 0.0
            await self._set_stage(
                job_id,
                "paused",
                prog,
                "Pauzaga qo‘yildi — istalgan payt davom ettirishingiz mumkin",
            )
            return True
        return False

    async def _run_full_pipeline(self, job_id: str, pause_ev: asyncio.Event) -> None:
        try:
            job = await db.get_job(job_id)
            if not job:
                return

            settings = load_settings()
            job_dir = JOBS_DIR / job_id
            chunks_dir = job_dir / "chunks"
            tts_dir = job_dir / "tts"
            out_dir = job_dir / "output"
            for d in (job_dir, chunks_dir, tts_dir, out_dir):
                d.mkdir(parents=True, exist_ok=True)

            source_video = Path(job["source_path"])
            original_flac = job_dir / "original_audio.flac"
            asr_wav = job_dir / "asr_16k.wav"

            # 1. PROBE
            await self._set_stage(job_id, "probing", 3.0, "Video tahlil qilinmoqda (FFprobe)...")
            info = await probe_video(source_video)
            await db.update_job(
                job_id,
                duration_sec=info.duration_sec,
                width=info.width,
                height=info.height,
            )

            if await self._check_paused(job_id, pause_ev):
                return

            # 2. AUDIO EXTRACTION (resumable: skip if already extracted)
            if not original_flac.exists() or not asr_wav.exists():
                await self._set_stage(
                    job_id,
                    "extracting",
                    8.0,
                    "Asl audio va fon musiqasi ajratib olinmoqda (FFmpeg)...",
                )
                await extract_audio_tracks(source_video, original_flac, asr_wav)

            if await self._check_paused(job_id, pause_ev):
                return

            # 3. ASR / EMBEDDED SUBTITLES (resumable chunk-by-chunk!)
            existing_segments = await db.get_segments(job_id)
            detected_lang = job.get("detected_language") or job["source_language"]

            if not existing_segments:
                used_embedded = False
                if job.get("use_embedded_subtitles"):
                    sub_stream = pick_matching_subtitle_stream(info.subtitle_streams, job["source_language"])
                    if sub_stream:
                        await self._set_stage(
                            job_id,
                            "transcribing",
                            20.0,
                            f"Video ichidagi tayyor subtitr topildi ({sub_stream.language}) — 1 soniyada ajratilmoqda...",
                        )
                        emb_srt = job_dir / "embedded_source.srt"
                        emb_segs = await extract_embedded_subtitle(source_video, sub_stream.stream_index, emb_srt)
                        if emb_segs:
                            await db.upsert_chunks(
                                job_id,
                                [
                                    {
                                        "chunk_index": 0,
                                        "start_sec": 0.0,
                                        "end_sec": info.duration_sec,
                                        "audio_path": str(asr_wav),
                                        "status": "done",
                                    }
                                ],
                            )
                            await db.replace_chunk_segments(job_id, 0, emb_segs)
                            await db.update_job(job_id, total_chunks=1, completed_chunks=1)
                            detected_lang = sub_stream.language if job["source_language"] == "auto" else job["source_language"]
                            used_embedded = True

                if not used_embedded:
                    chunks = await db.get_chunks(job_id)
                    if not chunks:
                        await self._set_stage(
                            job_id,
                            "extracting",
                            12.0,
                            "Uzoq video sukunat nuqtalaridan bo‘laklarga ajratilmoqda...",
                        )
                        chunks = await build_audio_chunks(
                            asr_wav,
                            info.duration_sec,
                            int(job["chunk_duration_sec"]),
                            chunks_dir,
                        )
                        await db.upsert_chunks(job_id, chunks)
                        await db.update_job(job_id, total_chunks=len(chunks), completed_chunks=0)

                    total_chunks = max(1, len(chunks))
                    done_count = sum(1 for c in chunks if c["status"] == "done")

                    for ch in chunks:
                        if ch["status"] == "done":
                            continue
                        if await self._check_paused(job_id, pause_ev):
                            return
                        c_idx = int(ch["chunk_index"])
                        pct = 14.0 + (done_count / total_chunks) * 26.0
                        await self._set_stage(
                            job_id,
                            "transcribing",
                            pct,
                            f"Nutq matnga o‘girilmoqda: {c_idx + 1}/{total_chunks}-bo‘lak...",
                            total_chunks=total_chunks,
                            completed_chunks=done_count,
                        )
                        segs, d_lang = await transcribe_chunk(
                            Path(ch["audio_path"]),
                            float(ch["start_sec"]),
                            source_language=job["source_language"],
                            engine_mode=job["engine_mode"],
                            whisper_model=job["whisper_model"],
                            gemini_api_key=settings.gemini_api_key,
                        )
                        if d_lang and detected_lang == "auto":
                            detected_lang = d_lang
                        await db.replace_chunk_segments(job_id, c_idx, segs)
                        await db.update_chunk_status(job_id, c_idx, "done")
                        done_count += 1
                        await db.update_job(job_id, completed_chunks=done_count)

                await db.update_job(job_id, detected_language=detected_lang)

            segments = await db.get_segments(job_id)
            if not segments:
                raise RuntimeError("Videoda nutq (dialog) topilmadi. Audio trekni tekshiring.")

            if await self._check_paused(job_id, pause_ev):
                return

            is_subtitle_only = (job.get("task_type") or "dubbing") == "subtitle_only"
            sub_lang_mode = job.get("subtitle_lang_mode") or "uzbek"
            target_lang = (job.get("subtitle_target_language") or "uz") if is_subtitle_only else "uz"
            target_lang_label = {
                "uz": "O‘zbek tiliga",
                "en": "Ingliz tiliga",
                "ru": "Rus tiliga",
                "ko": "Koreys tiliga",
                "zh": "Xitoy tiliga",
            }.get(target_lang, target_lang.upper())

            # 4. SPEAKER CLASSIFICATION (skip for standalone subtitle_only to keep it ultra-fast)
            if not is_subtitle_only:
                existing_speakers = await db.get_speakers(job_id)
                if not existing_speakers:
                    await self._set_stage(
                        job_id,
                        "transcribing",
                        43.0,
                        "Qahramonlar ovozi va jinsi tahlil qilinmoqda...",
                    )
                    segments, speakers = await asyncio.to_thread(
                        classify_speakers_for_segments,
                        asr_wav,
                        segments,
                        job["dub_mode"],
                        job["narrator_preset"],
                    )
                    await db.upsert_speakers(job_id, speakers)
                    for seg in segments:
                        await db.update_segment(
                            int(seg["id"]),
                            speaker_id=seg["speaker_id"],
                            emotion=seg.get("emotion", "neutral"),
                        )

            if await self._check_paused(job_id, pause_ev):
                return

            # 5. TRANSLATION (skip only if subtitle_only + source_only)
            needs_translation = not (is_subtitle_only and sub_lang_mode == "source_only")
            if needs_translation:
                untranslated = [s for s in segments if not (s.get("uzbek_text") or "").strip()]
                if untranslated:
                    glossary = await db.get_glossary(job_id)
                    base_pct = 55.0 if is_subtitle_only else 48.0
                    span_pct = 30.0 if is_subtitle_only else 14.0
                    await self._set_stage(
                        job_id,
                        "translating",
                        base_pct,
                        f"{target_lang_label} tarjima qilinmoqda ({len(untranslated)} ta dialog qatori)...",
                    )
                    batch_sz = 40
                    for start_i in range(0, len(untranslated), batch_sz):
                        if await self._check_paused(job_id, pause_ev):
                            return
                        batch = untranslated[start_i : start_i + batch_sz]
                        translated = await translate_segments(
                            batch,
                            source_language=detected_lang or job["source_language"],
                            glossary=glossary,
                            engine_mode=job["engine_mode"],
                            gemini_api_key=settings.gemini_api_key,
                            target_language=target_lang,
                        )
                        for seg in translated:
                            await db.update_segment(
                                int(seg["id"]),
                                uzbek_text=seg["uzbek_text"],
                                emotion=seg.get("emotion", "neutral"),
                                status="translated",
                            )
                        pct = base_pct + ((start_i + len(batch)) / max(1, len(untranslated))) * span_pct
                        await self._set_stage(
                            job_id,
                            "translating",
                            pct,
                            f"Tarjima jarayoni: {min(start_i + len(batch), len(untranslated))}/{len(untranslated)} qator...",
                        )

            if await self._check_paused(job_id, pause_ev):
                return

            # 6. STANDALONE SUBTITLE EXPORT vs FULL DUBBING
            if is_subtitle_only:
                await self._export_subtitles_only(job_id)
            else:
                await self._synthesize_mix_and_mux(job_id, pause_ev)

        except Exception as exc:
            logger.exception("Job %s xatolik bilan to'xtadi", job_id)
            await self._set_stage(
                job_id,
                "failed",
                0.0,
                f"Xatolik yuz berdi: {exc}",
                error_message=str(exc),
            )

    async def _run_rerender(self, job_id: str, pause_ev: asyncio.Event) -> None:
        try:
            job = await db.get_job(job_id)
            if job and (job.get("task_type") or "dubbing") == "subtitle_only":
                await self._export_subtitles_only(job_id)
            else:
                await self._synthesize_mix_and_mux(job_id, pause_ev)
        except Exception as exc:
            logger.exception("Rerender %s xatolik bilan to'xtadi", job_id)
            await self._set_stage(
                job_id,
                "failed",
                0.0,
                f"Qayta render xatosi: {exc}",
                error_message=str(exc),
            )

    async def _export_subtitles_only(self, job_id: str) -> None:
        job = await db.get_job(job_id)
        if not job:
            return
        job_dir = JOBS_DIR / job_id
        out_dir = job_dir / "output"
        out_dir.mkdir(parents=True, exist_ok=True)

        segments = await db.get_segments(job_id)
        lang_mode = job.get("subtitle_lang_mode") or "translated"
        target_lang = job.get("subtitle_target_language") or "uz"
        font_size = int(job.get("subtitle_font_size") or 52)
        position = job.get("subtitle_position") or "bottom"
        safe_title = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in job["title"]).strip("_") or job_id

        await self._set_stage(
            job_id,
            "muxing",
            90.0,
            "Chiroyli 16:9 ASS va SRT subtitr fayllari yaratilmoqda...",
        )
        file_suffix = "source" if lang_mode == "source_only" else f"{target_lang}_{lang_mode}"
        srt_path = out_dir / f"{safe_title}_{file_suffix}.srt"
        ass_path = out_dir / f"{safe_title}_{file_suffix}.ass"
        write_srt(segments, srt_path, lang_mode=lang_mode)
        write_ass(
            segments,
            ass_path,
            style_key=job["subtitle_style"],
            play_res_x=int(job["width"] or 1920),
            play_res_y=int(job["height"] or 1080),
            lang_mode=lang_mode,
            font_size=font_size,
            position=position,
        )

        out_video_str = ""
        sub_mode = job.get("subtitle_mode") or "files_only"
        if sub_mode != "files_only":
            ext = "mkv" if job["output_format"] == "mkv" else "mp4"
            out_video = out_dir / f"{safe_title}_{target_lang}_subtitled.{ext}"
            await self._set_stage(
                job_id,
                "muxing",
                95.0,
                f"Subtitrlar 16:9 {ext.upper()} videoga biriktirilmoqda...",
            )
            iso_map = {"uz": "uzb", "en": "eng", "ru": "rus", "ko": "kor", "zh": "zho"}
            title_map = {"uz": "O‘zbekcha", "en": "English", "ru": "Русский", "ko": "한국어", "zh": "中文"}
            t_name = title_map.get(target_lang, target_lang.upper())
            sub_title = (
                f"{t_name} + Asl til (Dava Uzdaub)"
                if lang_mode == "bilingual"
                else ("Asl til subtitri (Dava Uzdaub)" if lang_mode == "source_only" else f"{t_name} subtitr (Dava Uzdaub)")
            )
            lang_tag = (
                iso_map.get(target_lang, "und")
                if lang_mode != "source_only"
                else iso_map.get((job.get("detected_language") or ""), "und")
            )
            await mux_subtitle_only_video(
                source_video=Path(job["source_path"]),
                ass_path=ass_path,
                srt_path=srt_path,
                output_path=out_video,
                output_format=job["output_format"],
                subtitle_mode=sub_mode,
                lang_code=lang_tag,
                sub_title=sub_title,
            )
            out_video_str = str(out_video)

        await self._set_stage(
            job_id,
            "completed",
            100.0,
            "Tayyor! Subtitr fayllari (ASS + SRT)"
            + (" va 16:9 video" if out_video_str else "")
            + " muvaffaqiyatli yaratildi.",
            output_video_path=out_video_str,
            output_srt_path=str(srt_path),
            output_ass_path=str(ass_path),
            error_message="",
        )

    async def _synthesize_mix_and_mux(self, job_id: str, pause_ev: asyncio.Event) -> None:
        job = await db.get_job(job_id)
        if not job:
            return
        settings = load_settings()
        job_dir = JOBS_DIR / job_id
        tts_dir = job_dir / "tts"
        out_dir = job_dir / "output"
        tts_dir.mkdir(parents=True, exist_ok=True)
        out_dir.mkdir(parents=True, exist_ok=True)

        segments = await db.get_segments(job_id)
        speakers = await db.get_speakers(job_id)
        speaker_map = {sp["speaker_id"]: sp for sp in speakers}

        # 6A. VOICE SYNTHESIS (concurrent bounded pool = 4, resumable!)
        to_synth = [
            s
            for s in segments
            if (s.get("uzbek_text") or "").strip()
            and (
                s.get("status") != "synthesized"
                or not s.get("audio_path")
                or not Path(s["audio_path"]).exists()
            )
        ]

        if to_synth:
            await self._set_stage(
                job_id,
                "synthesizing",
                64.0,
                f"O‘zbekcha dublyaj ovozlari yaratilmoqda ({len(to_synth)} ta qator)...",
            )
            sem = asyncio.Semaphore(4)
            completed = 0
            total_to_synth = len(to_synth)

            async def _synth_one(seg: dict[str, Any]) -> None:
                nonlocal completed
                if pause_ev.is_set():
                    return
                async with sem:
                    if pause_ev.is_set():
                        return
                    sp = speaker_map.get(seg["speaker_id"], {})
                    preset_id = sp.get("voice_preset") or job["narrator_preset"]
                    custom_vid = sp.get("custom_voice_id") or ""
                    out_wav = tts_dir / f"seg_{int(seg['id']):06d}.wav"
                    slot_dur = max(0.5, float(seg["end_sec"]) - float(seg["start_sec"]))

                    await synthesize_line(
                        text=seg["uzbek_text"],
                        out_wav_path=out_wav,
                        preset_id=preset_id,
                        emotion=seg.get("emotion") or "neutral",
                        target_duration_sec=slot_dur,
                        engine_mode=job["engine_mode"],
                        gemini_api_key=settings.gemini_api_key,
                        custom_voice_id=custom_vid,
                    )
                    await db.update_segment(
                        int(seg["id"]),
                        audio_path=str(out_wav),
                        status="synthesized",
                    )
                    completed += 1
                    if completed % 5 == 0 or completed == total_to_synth:
                        pct = 64.0 + (completed / max(1, total_to_synth)) * 22.0
                        await self._set_stage(
                            job_id,
                            "synthesizing",
                            pct,
                            f"Ovozlashtirish: {completed}/{total_to_synth} qator tayyor...",
                        )

            await asyncio.gather(*(_synth_one(s) for s in to_synth))

        if await self._check_paused(job_id, pause_ev):
            return

        # Reload fresh segments
        segments = await db.get_segments(job_id)

        # 6B. STUDIO AUDIO MIXING (BGM/SFX preserved!)
        await self._set_stage(
            job_id,
            "mixing",
            88.0,
            "Studiya miks: o‘zbekcha dublyaj va fon musiqasi (BGM/SFX) birlashtirilmoqda...",
        )
        original_flac = job_dir / "original_audio.flac"
        dub_only_wav = job_dir / "dub_only.wav"
        final_mix_wav = out_dir / f"{job_id}_uzbek_mix.wav"

        await mix_cinema_audio(
            original_audio_path=original_flac,
            segments=segments,
            total_duration_sec=float(job["duration_sec"] or 10.0),
            dub_only_wav=dub_only_wav,
            final_mix_wav=final_mix_wav,
            ducking_level=float(job["ducking_level"]),
        )

        # 6C. SUBTITLES (16:9 Cinema ASS + SRT)
        await self._set_stage(
            job_id,
            "muxing",
            93.0,
            "Chiroyli 16:9 ASS va SRT o‘zbekcha subtitrlar tayyorlanmoqda...",
        )
        srt_path = out_dir / f"{job_id}_uz.srt"
        ass_path = out_dir / f"{job_id}_uz.ass"
        write_srt(segments, srt_path)
        write_ass(
            segments,
            ass_path,
            style_key=job["subtitle_style"],
            play_res_x=int(job["width"] or 1920),
            play_res_y=int(job["height"] or 1080),
        )

        # 6D. FINAL VIDEO MUXING (-c:v copy for ultra-fast lossless export)
        ext = "mkv" if job["output_format"] == "mkv" else "mp4"
        safe_title = "".join(c if c.isalnum() or c in ("-", "_") else "_" for c in job["title"]).strip("_") or job_id
        out_video = out_dir / f"{safe_title}_uzdub.{ext}"

        await self._set_stage(
            job_id,
            "muxing",
            96.0,
            f"16:9 tayyor {ext.upper()} video yig‘ilmoqda (Dual-Audio + Subtitr)...",
        )
        await mux_final_video(
            source_video=Path(job["source_path"]),
            dubbed_audio_wav=final_mix_wav,
            ass_path=ass_path,
            srt_path=srt_path,
            output_path=out_video,
            output_format=job["output_format"],
            subtitle_mode=job["subtitle_mode"],
        )

        await self._set_stage(
            job_id,
            "completed",
            100.0,
            "Tayyor! O‘zbekcha dublyaj va 16:9 video muvaffaqiyatli yakunlandi.",
            output_video_path=str(out_video),
            output_srt_path=str(srt_path),
            output_ass_path=str(ass_path),
            output_audio_path=str(final_mix_wav),
            error_message="",
        )


job_manager = JobManager()
