"""FastAPI entry point for the MistryBol API and static React app."""

from __future__ import annotations

import os
import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

try:
    from . import database
    from .parser import process_voice_command
except ImportError:  # Supports `uvicorn main:app` from backend/.
    import database  # type: ignore[no-redef]
    from parser import process_voice_command  # type: ignore[no-redef]


def get_cloud_ai_status() -> str:
    if os.getenv("SARVAM_API_KEY", "").strip() or os.getenv("OPENAI_API_KEY", "").strip():
        return "Cloud AI Enhancer: active"
    return "Cloud AI Enhancer: key not set (running local Hinglish engine)"


@asynccontextmanager
async def lifespan(_: FastAPI):
    database.init_db()
    yield


app = FastAPI(title="MistryBol API", version="1.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class VoiceCommandRequest(BaseModel):
    transcript: str = Field(default="", max_length=2000)
    confidence: float = Field(default=0.95, ge=0.0, le=1.0)


class StatusUpdateRequest(BaseModel):
    status: Literal["Diagnosed", "Approved", "Ready"]


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok", "cloud_ai_status": get_cloud_ai_status()}


@app.get("/api/jobs")
def jobs() -> dict:
    return {"jobs": database.get_all_jobs(), "counts": database.get_summary_counts(),
            "can_undo": database.can_undo(), "cloud_ai_status": get_cloud_ai_status()}


@app.post("/api/voice-command")
def voice_command(request: VoiceCommandRequest) -> dict:
    result = process_voice_command(request.transcript, request.confidence)
    return {**result, "jobs": database.get_all_jobs(), "counts": database.get_summary_counts(),
            "can_undo": database.can_undo(), "cloud_ai_status": get_cloud_ai_status()}


@app.post("/api/undo")
def undo() -> dict:
    label = database.restore_last_snapshot()
    spoken = "पिछला बदलाव हटा दिया। दोबारा बोलिए।" if label else "अभी कोई पिछला बदलाव नहीं है।"
    return {"jobs": database.get_all_jobs(), "counts": database.get_summary_counts(),
            "spoken_response": spoken, "can_undo": database.can_undo(),
            "cloud_ai_status": get_cloud_ai_status()}


@app.patch("/api/jobs/{job_id}/status")
def patch_job_status(job_id: int, request: StatusUpdateRequest) -> dict:
    try:
        database.save_undo_snapshot("Update status")
        job = database.update_job_status(job_id, request.status)
    except KeyError as error:
        raise HTTPException(status_code=404, detail=str(error)) from error
    return {"job_card": job, "jobs": database.get_all_jobs(), "counts": database.get_summary_counts(),
            "spoken_response": "स्टेटस अपडेट हो गया।",
            "can_undo": database.can_undo(), "cloud_ai_status": get_cloud_ai_status()}



class TTSRequest(BaseModel):
    text: str = Field(min_length=1, max_length=400)


@app.post("/api/tts")
async def synthesize(request: TTSRequest):
    """Optional online neural speech; the client falls back on HTTP 503."""
    try:
        import edge_tts
        async def generate():
            chunks = bytearray()
            async for chunk in edge_tts.Communicate(
                request.text, voice="hi-IN-SwaraNeural", rate="+8%"
            ).stream():
                if chunk["type"] == "audio":
                    chunks.extend(chunk["data"])
            if not chunks:
                raise RuntimeError("No speech audio")
            return bytes(chunks)
        audio = await asyncio.wait_for(generate(), timeout=6)
        return Response(audio, media_type="audio/mpeg", headers={"Cache-Control": "no-store"})
    except Exception as error:
        raise HTTPException(status_code=503, detail="Neural voice unavailable; use browser speech.") from error


ROOT = Path(__file__).resolve().parent
STATIC_CANDIDATES = [ROOT / "static", ROOT.parent / "frontend" / "dist"]
STATIC_DIR = next((path for path in STATIC_CANDIDATES if (path / "index.html").exists()), None)
if STATIC_DIR:
    assets = STATIC_DIR / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}")
    def spa_fallback(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        candidate = (STATIC_DIR / full_path).resolve()
        try:
            candidate.relative_to(STATIC_DIR.resolve())
        except ValueError:
            raise HTTPException(status_code=404, detail="Not found")
        if full_path and candidate.is_file():
            return FileResponse(candidate)
        return FileResponse(STATIC_DIR / "index.html")
