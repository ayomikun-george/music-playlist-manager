from typing import Optional, List

from datetime import datetime

from pydantic import BaseModel, ConfigDict, field_serializer


class SongCreate(BaseModel):
    title: str
    artist: str
    genre: str
    bpm: int
    popularity: int


class SongUpdate(BaseModel):
    title: Optional[str] = None
    artist: Optional[str] = None
    genre: Optional[str] = None
    bpm: Optional[int] = None
    popularity: Optional[int] = None


class SongResponse(BaseModel):
    id: int
    title: str
    artist: str
    genre: str
    bpm: Optional[int]
    popularity: Optional[int]
    spotify_id: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)

    @field_serializer("created_at")
    def serialize_created_at(self, value):
        if isinstance(value, datetime):
            return value.isoformat()
        return value


class PlaylistCreate(BaseModel):
    name: str
    description: Optional[str] = None


class PlaylistResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    type: str
    song_count: int

    model_config = ConfigDict(from_attributes=True)


class PlaylistDetailResponse(BaseModel):
    id: int
    name: str
    description: Optional[str]
    type: str
    songs: List[SongResponse]

    model_config = ConfigDict(from_attributes=True)
