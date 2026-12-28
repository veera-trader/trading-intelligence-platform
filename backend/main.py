
import os
import re
from urllib.parse import urlparse, parse_qs

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, HttpUrl
from youtube_transcript_api import YouTubeTranscriptApi
from google import genai

app = FastAPI(
    title="Trading Personal AI",
    description="YouTube Trading Knowledge System API",
    version="2.0.0"
)


class ImportRequest(BaseModel):
    url: HttpUrl


def identify_youtube_url(url: str):
    parsed = urlparse(str(url))
    host = (parsed.hostname or "").lower()
    path = parsed.path

    if host in ("youtu.be", "www.youtu.be"):
        video_id = path.strip("/").split("/")[0]
        if re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return {"type": "video", "id": video_id}

    if host in ("youtube.com", "www.youtube.com", "m.youtube.com"):
        params = parse_qs(parsed.query)

        video_id = params.get("v", [None])[0]
        playlist_id = params.get("list", [None])[0]

        if video_id and re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
            return {"type": "video", "id": video_id}

        if playlist_id and re.fullmatch(r"[A-Za-z0-9_-]+", playlist_id):
            return {"type": "playlist", "id": playlist_id}

        match = re.match(r"^/(?:shorts|embed)/([A-Za-z0-9_-]{11})", path)
        if match:
            return {"type": "video", "id": match.group(1)}

    raise HTTPException(
        status_code=400,
        detail="Invalid or unsupported YouTube URL"
    )


def extract_transcript(video_id: str):
    try:
        api = YouTubeTranscriptApi()
        transcript = api.fetch(
            video_id,
            languages=["en", "ta"]
        )

        return " ".join(
            snippet.text for snippet in transcript
        )

    except Exception as error:
        raise HTTPException(
            status_code=422,
            detail=f"Transcript extraction failed: {str(error)}"
        )


def generate_summary(transcript: str):
    api_key = os.getenv("GEMINI_API_KEY")

    if not api_key:
        return {
            "status": "waiting_for_api_key",
            "summary": None
        }

    try:
        client = genai.Client(api_key=api_key)

        response = client.models.generate_content(
            model="gemini-2.5-flash",
            contents=(
                "Create a detailed educational summary of this "
                "trading video transcript. Explain the concepts, "
                "terminology, strategies discussed, examples, "
                "and important lessons. Do not invent information.\n\n"
                + transcript[:100000]
            )
        )

        return {
            "status": "completed",
            "summary": response.text
        }

    except Exception as error:
        return {
            "status": "failed",
            "summary": None,
            "error": str(error)
        }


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

    if result["type"] == "playlist":
        return {
            "status": "recognized",
            "video_type": "playlist",
            "youtube_id": result["id"],
            "message": "Playlist recognized. Playlist processing is not implemented yet."
        }

    transcript = extract_transcript(result["id"])
    summary_result = generate_summary(transcript)

    return {
        "status": "processed",
        "video_type": "video",
        "youtube_id": result["id"],
        "transcript": transcript,
        "transcript_length": len(transcript),
        "summary_status": summary_result["status"],
        "summary": summary_result.get("summary"),
        "summary_error": summary_result.get("error")
    }
