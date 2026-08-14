"""Stateless Aede API, download worker, and production SPA server."""

from __future__ import annotations

import asyncio
import json
import logging
import os
from pathlib import Path
import tempfile
import zipfile
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from starlette.background import BackgroundTask

from config import (
    AUDIO_PROVIDER_CHOICES,
    BITRATE_CHOICES,
    _coerce_settings,
    FORMAT_CHOICES,
    LYRICS_PROVIDER_CHOICES,
    OVERWRITE_CHOICES,
    ensure_temp_dir,
)
from events import EventBus
from models import (
    JobReq,
    JobResp,
    RecommendationResp,
    ResolveReq,
    ResolveResp,
    Settings,
    SongDTO,
)
from services.engine import Engine
from services.media import audio_mime

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")

bus = EventBus()
engine = Engine(bus)


@asynccontextmanager
async def lifespan(_: FastAPI):
    ensure_temp_dir()
    loop = asyncio.get_event_loop()
    bus.bind_loop(loop)
    engine.start(loop)
    yield


app = FastAPI(title="Aede", version="1.0.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- meta ----------------------------------------------------------------------


@app.get("/api/health")
def health():
    return engine.health()


@app.get("/api/options")
def options():
    return {
        "format": FORMAT_CHOICES,
        "bitrate": BITRATE_CHOICES,
        "overwrite": OVERWRITE_CHOICES,
        "audio_providers": AUDIO_PROVIDER_CHOICES,
        "lyrics_providers": LYRICS_PROVIDER_CHOICES,
    }


# --- search / resolve ----------------------------------------------------------


@app.get("/api/search")
async def search(q: str):
    if not engine.spotify_ready:
        raise HTTPException(503, "Spotify client not ready")
    if not q.strip():
        return []
    try:
        return await engine.search(q.strip())
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Search failed: {exc}") from exc


@app.post("/api/resolve", response_model=ResolveResp)
async def resolve(req: ResolveReq):
    if not engine.spotify_ready:
        raise HTTPException(503, "Spotify client not ready")
    query = req.query.strip()
    if not query:
        raise HTTPException(400, "Empty query")
    try:
        songs = await engine.resolve([query])
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Could not resolve: {exc}") from exc
    dtos = [SongDTO(**engine.song_to_dto(s)) for s in songs]
    return ResolveResp(query=query, count=len(dtos), songs=dtos)


@app.get("/api/recommendations", response_model=RecommendationResp)
async def recommendations(title: str, artist: str, album: str = ""):
    title = title.strip()
    artist = artist.strip()
    if not title or not artist:
        raise HTTPException(400, "Title and artist are required")
    try:
        return await engine.recommend(title, artist, album.strip())
    except LookupError as exc:
        raise HTTPException(404, str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Recommendations unavailable: {exc}") from exc


# --- jobs ----------------------------------------------------------------------


@app.post("/api/jobs", response_model=JobResp)
async def create_job(req: JobReq):
    queries = [q for q in req.queries if q and q.strip()]
    if not queries:
        raise HTTPException(400, "No queries provided")
    if not engine.spotify_ready:
        raise HTTPException(503, "Spotify client not ready")
    if not engine.downloader_ready:
        raise HTTPException(503, "Downloads disabled: ffmpeg not available")
    try:
        return await engine.start_job(queries, req.name)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(502, f"Could not start job: {exc}") from exc


@app.get("/api/jobs")
def list_jobs():
    return [_public_job(job) for job in engine.jobs.values()]


@app.get("/api/jobs/{job_id}")
def get_job(job_id: str):
    job = engine.jobs.get(job_id)
    if job is None:
        raise HTTPException(404, "Job not found")
    return _public_job(job)


def _public_job(job: dict):
    """Never expose temporary server paths through the public job API."""
    return {key: value for key, value in job.items() if key != "files"}


# --- live progress (SSE) -------------------------------------------------------


@app.get("/api/events")
async def events(request: Request):
    queue = await bus.subscribe()

    async def gen():
        try:
            yield 'data: {"type":"hello"}\n\n'
            while True:
                if await request.is_disconnected():
                    break
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                    yield f"data: {json.dumps(event)}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
        finally:
            bus.unsubscribe(queue)

    return StreamingResponse(
        gen(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# --- one-time job results ------------------------------------------------------


def _remove_delivered(job_id: str, extra: str | None = None) -> None:
    if extra:
        Path(extra).unlink(missing_ok=True)
    engine.cleanup_result(job_id)


@app.get("/api/jobs/{job_id}/result")
def download_result(job_id: str):
    """Deliver a completed result once, then erase every temporary media file."""
    try:
        files = engine.consume_result(job_id)
    except KeyError as exc:
        raise HTTPException(404, "Job not found") from exc
    except RuntimeError as exc:
        detail = "Result already downloaded" if str(exc) == "consumed" else "Result not ready"
        raise HTTPException(410 if str(exc) == "consumed" else 409, detail) from exc

    if len(files) == 1:
        item = files[0]
        return FileResponse(
            item,
            filename=item.name,
            media_type=audio_mime(item),
            background=BackgroundTask(_remove_delivered, job_id),
        )

    tmp = tempfile.NamedTemporaryFile(prefix="aede-", suffix=".zip", delete=False)
    tmp.close()
    used: set = set()
    # ZIP_STORED: audio is already compressed, so skip the extra CPU.
    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_STORED) as archive:
        for item in files:
            name = item.name
            if name in used:  # de-duplicate identical filenames from different folders
                stem, suffix = os.path.splitext(name)
                i = 1
                while f"{stem} ({i}){suffix}" in used:
                    i += 1
                name = f"{stem} ({i}){suffix}"
            used.add(name)
            archive.write(item, arcname=name)

    return FileResponse(
        tmp.name,
        filename="aede.zip",
        media_type="application/zip",
        background=BackgroundTask(_remove_delivered, job_id, tmp.name),
    )


# --- settings ------------------------------------------------------------------


@app.get("/api/settings")
def get_settings():
    return engine.settings


@app.put("/api/settings")
def put_settings(payload: Settings):
    clean = _coerce_settings(payload.model_dump())
    engine.reconfigure(clean)
    return clean


# In the production image Vite assets are copied here. API routes above retain
# priority; every other path is handled as a static SPA request.
STATIC_DIR = Path(os.environ.get("STATIC_DIR", "/app/static"))
app.mount("/", StaticFiles(directory=STATIC_DIR, html=True, check_dir=False), name="spa")
