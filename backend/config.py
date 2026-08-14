"""
Stateless configuration for Aede.

Downloaded media is written only beneath the operating system's temporary directory.
Downloader behavior is fixed in code; only worker concurrency is deploy-time configurable.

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

DEFAULT_OUTPUT_TEMPLATE = "{artists} - {title}.{output-ext}"
THREADS = max(1, min(16, int(os.environ.get("THREADS", "4"))))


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


def build_downloader_options() -> Dict[str, Any]:
    """Return the fixed, stateless spotDL configuration."""
    output = str(DOWNLOAD_DIR / DEFAULT_OUTPUT_TEMPLATE)
    return {
        "simple_tui": True,
        "load_config": False,
        "scan_for_songs": False,
        "output": output,
        "format": "mp3",
        "bitrate": "128k",
        "threads": THREADS,
        "audio_providers": ["youtube-music"],
        "lyrics_providers": ["genius", "azlyrics", "musixmatch"],
        "sponsor_block": False,
        "generate_lrc": False,
        "skip_explicit": False,
        "overwrite": "skip",
        "cookie_file": cookie_file(),
        "log_level": "INFO",
    }
