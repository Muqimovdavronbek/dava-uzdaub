from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Optional

import aiosqlite

from app.config import DB_PATH

SCHEMA_SQL = """
PRAGMA journal_mode=WAL;
PRAGMA foreign_keys=ON;

CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source_path TEXT NOT NULL,
    source_language TEXT NOT NULL DEFAULT 'auto',
    detected_language TEXT DEFAULT '',
    task_type TEXT NOT NULL DEFAULT 'dubbing',
    subtitle_lang_mode TEXT NOT NULL DEFAULT 'uzbek',
    subtitle_target_language TEXT NOT NULL DEFAULT 'uz',
    subtitle_font_size INTEGER NOT NULL DEFAULT 52,
    subtitle_position TEXT NOT NULL DEFAULT 'bottom',
    dub_mode TEXT NOT NULL DEFAULT 'multi_speaker',
    engine_mode TEXT NOT NULL DEFAULT 'free',
    narrator_preset TEXT NOT NULL DEFAULT 'cinema_baritone',
    subtitle_style TEXT NOT NULL DEFAULT 'cinema_gold',
    subtitle_mode TEXT NOT NULL DEFAULT 'soft',
    output_format TEXT NOT NULL DEFAULT 'mkv',
    ducking_level REAL NOT NULL DEFAULT 0.22,
    use_embedded_subtitles INTEGER NOT NULL DEFAULT 1,
    whisper_model TEXT NOT NULL DEFAULT 'base',
    chunk_duration_sec INTEGER NOT NULL DEFAULT 600,
    duration_sec REAL DEFAULT 0.0,
    width INTEGER DEFAULT 0,
    height INTEGER DEFAULT 0,
    status TEXT NOT NULL DEFAULT 'queued',
    stage_message TEXT DEFAULT 'Navbatda kutmoqda',
    progress REAL NOT NULL DEFAULT 0.0,
    total_chunks INTEGER DEFAULT 0,
    completed_chunks INTEGER DEFAULT 0,
    output_video_path TEXT DEFAULT '',
    output_srt_path TEXT DEFAULT '',
    output_ass_path TEXT DEFAULT '',
    output_audio_path TEXT DEFAULT '',
    error_message TEXT DEFAULT '',
    created_at REAL NOT NULL,
    updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    start_sec REAL NOT NULL,
    end_sec REAL NOT NULL,
    audio_path TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    UNIQUE(job_id, chunk_index),
    FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS speakers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    speaker_id TEXT NOT NULL,
    label TEXT NOT NULL,
    gender TEXT NOT NULL DEFAULT 'male',
    avg_pitch_hz REAL DEFAULT 130.0,
    voice_preset TEXT NOT NULL DEFAULT 'cinema_baritone',
    custom_voice_id TEXT DEFAULT '',
    sample_path TEXT DEFAULT '',
    line_count INTEGER DEFAULT 0,
    UNIQUE(job_id, speaker_id),
    FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS segments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL DEFAULT 0,
    idx INTEGER NOT NULL,
    start_sec REAL NOT NULL,
    end_sec REAL NOT NULL,
    speaker_id TEXT NOT NULL DEFAULT 'spk_0',
    source_text TEXT NOT NULL DEFAULT '',
    uzbek_text TEXT NOT NULL DEFAULT '',
    emotion TEXT NOT NULL DEFAULT 'neutral',
    audio_path TEXT DEFAULT '',
    status TEXT NOT NULL DEFAULT 'pending',
    FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS glossary (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    job_id TEXT NOT NULL,
    source_term TEXT NOT NULL,
    uzbek_term TEXT NOT NULL,
    note TEXT DEFAULT '',
    UNIQUE(job_id, source_term),
    FOREIGN KEY(job_id) REFERENCES jobs(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_segments_job_idx ON segments(job_id, idx);
CREATE INDEX IF NOT EXISTS idx_chunks_job_idx ON chunks(job_id, chunk_index);
"""


async def init_db(db_path: Path = DB_PATH) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    async with aiosqlite.connect(db_path) as db:
        await db.executescript(SCHEMA_SQL)
        # Safe schema migration for existing databases
        cur = await db.execute("PRAGMA table_info(jobs)")
        cols = {row[1] for row in await cur.fetchall()}
        if "task_type" not in cols:
            await db.execute("ALTER TABLE jobs ADD COLUMN task_type TEXT NOT NULL DEFAULT 'dubbing'")
        if "subtitle_lang_mode" not in cols:
            await db.execute("ALTER TABLE jobs ADD COLUMN subtitle_lang_mode TEXT NOT NULL DEFAULT 'uzbek'")
        if "subtitle_target_language" not in cols:
            await db.execute("ALTER TABLE jobs ADD COLUMN subtitle_target_language TEXT NOT NULL DEFAULT 'uz'")
        if "subtitle_font_size" not in cols:
            await db.execute("ALTER TABLE jobs ADD COLUMN subtitle_font_size INTEGER NOT NULL DEFAULT 52")
        if "subtitle_position" not in cols:
            await db.execute("ALTER TABLE jobs ADD COLUMN subtitle_position TEXT NOT NULL DEFAULT 'bottom'")
        await db.commit()


async def get_db(db_path: Path = DB_PATH) -> aiosqlite.Connection:
    conn = await aiosqlite.connect(db_path)
    conn.row_factory = aiosqlite.Row
    await conn.execute("PRAGMA foreign_keys=ON;")
    return conn


async def create_job_record(job: dict[str, Any], db_path: Path = DB_PATH) -> dict[str, Any]:
    now = time.time()
    job["created_at"] = now
    job["updated_at"] = now
    cols = list(job.keys())
    placeholders = ", ".join("?" for _ in cols)
    sql = f"INSERT INTO jobs ({', '.join(cols)}) VALUES ({placeholders})"
    async with aiosqlite.connect(db_path) as db:
        await db.execute(sql, [job[c] for c in cols])
        await db.commit()
    return job


async def update_job(job_id: str, db_path: Path = DB_PATH, **fields: Any) -> None:
    if not fields:
        return
    fields["updated_at"] = time.time()
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [job_id]
    async with aiosqlite.connect(db_path) as db:
        await db.execute(f"UPDATE jobs SET {assignments} WHERE id = ?", values)
        await db.commit()


async def get_job(job_id: str, db_path: Path = DB_PATH) -> Optional[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM jobs WHERE id = ?", (job_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def list_jobs(db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute("SELECT * FROM jobs ORDER BY created_at DESC")
        rows = await cur.fetchall()
        return [dict(r) for r in rows]


async def delete_job_record(job_id: str, db_path: Path = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute("PRAGMA foreign_keys=ON;")
        await db.execute("DELETE FROM jobs WHERE id = ?", (job_id,))
        await db.commit()


async def upsert_chunks(job_id: str, chunks: list[dict[str, Any]], db_path: Path = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        for ch in chunks:
            await db.execute(
                """
                INSERT INTO chunks (job_id, chunk_index, start_sec, end_sec, audio_path, status)
                VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id, chunk_index) DO UPDATE SET
                    start_sec=excluded.start_sec,
                    end_sec=excluded.end_sec,
                    audio_path=excluded.audio_path
                """,
                (
                    job_id,
                    ch["chunk_index"],
                    ch["start_sec"],
                    ch["end_sec"],
                    ch.get("audio_path", ""),
                    ch.get("status", "pending"),
                ),
            )
        await db.commit()


async def get_chunks(job_id: str, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM chunks WHERE job_id = ? ORDER BY chunk_index ASC",
            (job_id,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def update_chunk_status(
    job_id: str, chunk_index: int, status: str, db_path: Path = DB_PATH
) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            "UPDATE chunks SET status = ? WHERE job_id = ? AND chunk_index = ?",
            (status, job_id, chunk_index),
        )
        await db.commit()


async def replace_chunk_segments(
    job_id: str, chunk_index: int, segments: list[dict[str, Any]], db_path: Path = DB_PATH
) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute(
            "DELETE FROM segments WHERE job_id = ? AND chunk_index = ?",
            (job_id, chunk_index),
        )
        for seg in segments:
            await db.execute(
                """
                INSERT INTO segments
                (job_id, chunk_index, idx, start_sec, end_sec, speaker_id, source_text, uzbek_text, emotion, audio_path, status)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    job_id,
                    chunk_index,
                    seg["idx"],
                    seg["start_sec"],
                    seg["end_sec"],
                    seg.get("speaker_id", "spk_0"),
                    seg.get("source_text", ""),
                    seg.get("uzbek_text", ""),
                    seg.get("emotion", "neutral"),
                    seg.get("audio_path", ""),
                    seg.get("status", "transcribed"),
                ),
            )
        await db.commit()


async def get_segments(job_id: str, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM segments WHERE job_id = ? ORDER BY start_sec ASC, idx ASC",
            (job_id,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def update_segment(seg_id: int, db_path: Path = DB_PATH, **fields: Any) -> Optional[dict[str, Any]]:
    if not fields:
        return None
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [seg_id]
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(f"UPDATE segments SET {assignments} WHERE id = ?", values)
        await db.commit()
        cur = await db.execute("SELECT * FROM segments WHERE id = ?", (seg_id,))
        row = await cur.fetchone()
        return dict(row) if row else None


async def upsert_speakers(job_id: str, speakers: list[dict[str, Any]], db_path: Path = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        for sp in speakers:
            await db.execute(
                """
                INSERT INTO speakers (job_id, speaker_id, label, gender, avg_pitch_hz, voice_preset, custom_voice_id, sample_path, line_count)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(job_id, speaker_id) DO UPDATE SET
                    label=excluded.label,
                    gender=excluded.gender,
                    avg_pitch_hz=excluded.avg_pitch_hz,
                    voice_preset=excluded.voice_preset,
                    line_count=excluded.line_count
                """,
                (
                    job_id,
                    sp["speaker_id"],
                    sp["label"],
                    sp.get("gender", "male"),
                    sp.get("avg_pitch_hz", 130.0),
                    sp.get("voice_preset", "cinema_baritone"),
                    sp.get("custom_voice_id", ""),
                    sp.get("sample_path", ""),
                    sp.get("line_count", 0),
                ),
            )
        await db.commit()


async def get_speakers(job_id: str, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT * FROM speakers WHERE job_id = ? ORDER BY line_count DESC, speaker_id ASC",
            (job_id,),
        )
        return [dict(r) for r in await cur.fetchall()]


async def update_speaker(
    job_id: str, speaker_id: str, db_path: Path = DB_PATH, **fields: Any
) -> Optional[dict[str, Any]]:
    if not fields:
        return None
    assignments = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [job_id, speaker_id]
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        await db.execute(
            f"UPDATE speakers SET {assignments} WHERE job_id = ? AND speaker_id = ?",
            values,
        )
        await db.commit()
        cur = await db.execute(
            "SELECT * FROM speakers WHERE job_id = ? AND speaker_id = ?",
            (job_id, speaker_id),
        )
        row = await cur.fetchone()
        return dict(row) if row else None


async def set_glossary(job_id: str, items: list[dict[str, str]], db_path: Path = DB_PATH) -> None:
    async with aiosqlite.connect(db_path) as db:
        await db.execute("DELETE FROM glossary WHERE job_id = ?", (job_id,))
        for item in items:
            src = item.get("source_term", "").strip()
            uz = item.get("uzbek_term", "").strip()
            if src and uz:
                await db.execute(
                    "INSERT OR REPLACE INTO glossary (job_id, source_term, uzbek_term, note) VALUES (?, ?, ?, ?)",
                    (job_id, src, uz, item.get("note", "")),
                )
        await db.commit()


async def get_glossary(job_id: str, db_path: Path = DB_PATH) -> list[dict[str, Any]]:
    async with aiosqlite.connect(db_path) as db:
        db.row_factory = aiosqlite.Row
        cur = await db.execute(
            "SELECT source_term, uzbek_term, note FROM glossary WHERE job_id = ? ORDER BY id ASC",
            (job_id,),
        )
        return [dict(r) for r in await cur.fetchall()]
