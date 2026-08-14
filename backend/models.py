"""Pydantic request/response models (spotdl-free, so importable everywhere)."""

from __future__ import annotations

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


class SongDTO(BaseModel):
    """A resolved Spotify track, flattened for the frontend."""

    url: str
    name: str = ""
    artist: str = ""
    artists: List[str] = Field(default_factory=list)
    album: str = ""
    album_artist: str = ""
    cover_url: Optional[str] = None
    duration: int = 0
    year: Optional[int] = None
    explicit: bool = False
    genres: List[str] = Field(default_factory=list)
    track_number: Optional[int] = None
    tracks_count: Optional[int] = None
    popularity: Optional[int] = None
    isrc: Optional[str] = None
    list_name: Optional[str] = None
    list_position: Optional[int] = None
    downloaded: bool = False


class ResolveReq(BaseModel):
    query: str


class ResolveResp(BaseModel):
    query: str
    count: int
    songs: List[SongDTO]


class RecommendationItem(BaseModel):
    """A YouTube Music discovery result that can be searched through spotDL."""

    kind: Literal["song", "artist", "album"]
    title: str
    subtitle: str = ""
    cover_url: Optional[str] = None
    query: str


class RecommendationResp(BaseModel):
    seed_title: str
    seed_artist: str
    songs: List[RecommendationItem] = Field(default_factory=list)
    artists: List[RecommendationItem] = Field(default_factory=list)
    albums: List[RecommendationItem] = Field(default_factory=list)


class JobReq(BaseModel):
    """A download request: a list of Spotify URLs and/or free-text queries."""

    queries: List[str] = Field(default_factory=list)
    name: Optional[str] = None


class JobSong(BaseModel):
    url: str
    name: str = ""
    artist: str = ""
    cover_url: Optional[str] = None
    progress: int = 0
    status: str = "Queued"


class JobResp(BaseModel):
    job_id: str
    name: Optional[str] = None
    count: int
    songs: List[JobSong]
    status: str = "running"
    result_ready: bool = False
