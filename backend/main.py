
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from urllib.parse import urlparse, parse_qs
import re

app = FastAPI(
    title="Trading Personal AI",
    description="YouTube Trading Knowledge System API",
    version="1.0.0"
)

class ImportRequest(BaseModel):
    url: HttpUrl

def identify_youtube_url(url: str):
    parsed = urlparse(str(url))
    host = parsed.netloc.lower()
    path = parsed.path

    if host.endswith("youtu.be"):
        video_id = path.strip("/").split("/")[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return {"type": "video", "id": video_id}

    if host.endswith("youtube.com"):
        params = parse_qs(parsed.query)

        video_id = params.get("v", [None])[0]
        playlist_id = params.get("list", [None])[0]

        if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return {"type": "video", "id": video_id}

        if playlist_id and re.fullmatch(r"[A-Za-z0-9_-]+", playlist_id):
            return {"type": "playlist", "id": playlist_id}

        if path.startswith("/shorts/") or path.startswith("/embed/"):
            video_id = path.split("/")[2]
            if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
                return {"type": "video", "id": video_id}

    raise HTTPException(
        status_code=400,
        detail="Invalid or unsupported YouTube URL"
    )

@app.get("/")
def home():
    return {
        "status": "online",
        "system": "Trading Personal AI",
        "message": "Backend API is running"
    }

@app.get("/health")
def health():
    return {"status": "healthy"}

@app.post("/api/import")
def import_youtube(request: ImportRequest):
    result = identify_youtube_url(str(request.url))

    return {
        "status": "accepted",
        "message": "YouTube URL identified successfully",
        "video_type": result["type"],
        "youtube_id": result["id"],
        "processing": "not_started"
    }
