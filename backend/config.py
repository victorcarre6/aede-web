"""
Stateless configuration for Aede.

Downloaded media is written only beneath the operating system's temporary directory.
Editable settings live in memory and intentionally reset on every deployment/restart.

This module never imports spotdl, so the app and its tests stay importable even when
spotdl/ffmpeg are not installed.
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path
from typing import Any, Dict, Optional

TEMP_ROOT = Path(tempfile.gettempdir()) / "aede"
DOWNLOAD_DIR = TEMP_ROOT / "downloads"

# --- Choice lists (kept in sync with spotdl) -----------------------------------

FORMAT_CHOICES = ["mp3", "flac", "ogg", "opus", "m4a", "wav"]
BITRATE_CHOICES = ["auto", "disable", "96k", "128k", "160k", "192k", "256k", "320k"]
OVERWRITE_CHOICES = ["skip", "metadata", "force"]
AUDIO_PROVIDER_CHOICES = ["youtube-music", "youtube", "soundcloud", "bandcamp", "piped"]
LYRICS_PROVIDER_CHOICES = ["genius", "musixmatch", "azlyrics", "synced"]

DEFAULT_OUTPUT_TEMPLATE = "{artists} - {title}.{output-ext}"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "format": "mp3",
    "bitrate": "128k",
    "threads": int(os.environ.get("THREADS", "4")),
    "output_template": DEFAULT_OUTPUT_TEMPLATE,
    "audio_providers": ["youtube-music"],
    "lyrics_providers": ["genius", "azlyrics", "musixmatch"],
    "sponsor_block": False,
    "generate_lrc": False,
    "skip_explicit": False,
    "overwrite": "skip",
}


def ensure_temp_dir() -> None:
    """Create the process-local working directory used for unfinished results."""
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)


def cookie_file() -> Optional[str]:
    """Return the YouTube ``cookies.txt`` path if configured and present, else None."""
    raw = os.environ.get("SPOTDL_COOKIE_PATH")
    if not raw:
        return None
    path = Path(raw).expanduser()
    return str(path) if path.is_file() else None


def _coerce_settings(raw: Dict[str, Any]) -> Dict[str, Any]:
    """Validate/clamp a settings dict against the defaults; drop unknown keys."""
    out = dict(DEFAULT_SETTINGS)
    if not isinstance(raw, dict):
        return out

    def _one_of(key: str, choices: list) -> None:
        val = raw.get(key)
        if isinstance(val, str) and val in choices:
            out[key] = val

    def _list_of(key: str, choices: list) -> None:
        val = raw.get(key)
        if isinstance(val, list):
            filtered = [v for v in val if v in choices]
            if filtered:
                out[key] = filtered

    def _bool(key: str) -> None:
        if isinstance(raw.get(key), bool):
            out[key] = raw[key]

    _one_of("format", FORMAT_CHOICES)
    _one_of("bitrate", BITRATE_CHOICES)
    _one_of("overwrite", OVERWRITE_CHOICES)
    _list_of("audio_providers", AUDIO_PROVIDER_CHOICES)
    _list_of("lyrics_providers", LYRICS_PROVIDER_CHOICES)
    _bool("sponsor_block")
    _bool("generate_lrc")
    _bool("skip_explicit")

    threads = raw.get("threads")
    if isinstance(threads, int) and not isinstance(threads, bool):
        out["threads"] = max(1, min(16, threads))

    template = raw.get("output_template")
    if isinstance(template, str) and template.strip() and "{output-ext}" in template:
        out["output_template"] = template.strip()

    return out


def build_downloader_options(settings: Dict[str, Any]) -> Dict[str, Any]:
    """Map our editable settings to a spotdl DownloaderOptions patch.

    Only the keys we care about are set; spotdl fills the rest with its own defaults.
    ``simple_tui`` is forced on so spotdl never spawns a Rich live display on the server.
    """
    output = str(DOWNLOAD_DIR / settings["output_template"])
    return {
        "simple_tui": True,
        "load_config": False,
        "scan_for_songs": False,
        "output": output,
        "format": settings["format"],
        "bitrate": settings["bitrate"],
        "threads": settings["threads"],
        "audio_providers": settings["audio_providers"],
        "lyrics_providers": settings["lyrics_providers"],
        "sponsor_block": settings["sponsor_block"],
        "generate_lrc": settings["generate_lrc"],
        "skip_explicit": settings["skip_explicit"],
        "overwrite": settings["overwrite"],
        "cookie_file": cookie_file(),
        "log_level": "INFO",
    }
