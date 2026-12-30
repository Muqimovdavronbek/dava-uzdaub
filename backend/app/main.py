from __future__ import annotations

import asyncio
import shutil
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app import db
from app.config import load_settings
from app.pipeline.orchestrator import job_manager
from app.routers import jobs, settings, voices


@asynccontextmanager
async def lifespan(_app: FastAPI):
    await db.init_db()
    yield


app = FastAPI(
    title="Dava Uzdaub API",
    description="Dava Uzdaub — Xitoy, Ingliz, Rus va Koreys film/animelarini o‘zbek tiliga dublyaj va ko‘p tilli 16:9 subtitr studiyasi",
    version="1.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_pna_header(request, call_next):
    response = await call_next(request)
    response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response

app.include_router(jobs.router)
app.include_router(voices.router)
app.include_router(settings.router)


@app.get("/api/health")
async def health() -> dict:
    s = load_settings()
    return {
        "status": "ok",
        "ffmpeg_installed": shutil.which("ffmpeg") is not None,
        "zero_key_ready": True,
        "pro_gemini_ready": bool(s.gemini_api_key.strip()),
        "supported_languages": [
            {"code": "auto", "label": "Avtomatik aniqlash"},
            {"code": "zh", "label": "Xitoy tili (中文 / Donghua / Filmlar)"},
            {"code": "en", "label": "Ingliz tili (English / Hollywood / Anime)"},
            {"code": "ru", "label": "Rus tili (Русский)"},
            {"code": "ko", "label": "Koreys tili (한국어 / K-Drama / Filmlar)"},
        ],
    }


@app.websocket("/ws/jobs/{job_id}")
async def job_progress_ws(websocket: WebSocket, job_id: str) -> None:
    await websocket.accept()
    queue = job_manager.subscribe(job_id)
    try:
        # Send immediate current snapshot
        job = await db.get_job(job_id)
        if job:
            await websocket.send_json(
                {
                    "job_id": job_id,
                    "status": job["status"],
                    "progress": job["progress"],
                    "stage_message": job["stage_message"],
                    "completed_chunks": job["completed_chunks"],
                    "total_chunks": job["total_chunks"],
                }
            )
        while True:
            try:
                msg = await asyncio.wait_for(queue.get(), timeout=20.0)
                await websocket.send_json(msg)
            except asyncio.TimeoutError:
                await websocket.send_json({"type": "ping"})
    except WebSocketDisconnect:
        pass
    finally:
        job_manager.unsubscribe(job_id, queue)
