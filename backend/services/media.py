"""Small helpers for ephemeral result delivery and runtime health."""

from __future__ import annotations

import mimetypes
import shutil
from pathlib import Path

_AUDIO_MIME = {
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
    ".m4a": "audio/mp4",
    ".wav": "audio/wav",
}

def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def audio_mime(path: Path) -> str:
    return _AUDIO_MIME.get(path.suffix.lower()) or (
        mimetypes.guess_type(str(path))[0] or "application/octet-stream"
    )
