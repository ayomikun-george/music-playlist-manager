from typing import List, Optional

from sqlalchemy.orm import Session

from app.models.models import Song
from app.schemas.schemas import SongCreate, SongUpdate


def create_song(db: Session, song_data: SongCreate) -> Song:
    song = Song(
        title=song_data.title,
        artist=song_data.artist,
        genre=song_data.genre,
        bpm=song_data.bpm,
        popularity=song_data.popularity,
    )
    db.add(song)
    db.commit()
    db.refresh(song)
    return song


def get_songs(db: Session) -> List[Song]:
    return db.query(Song).all()


def get_song(db: Session, song_id: int) -> Optional[Song]:
    return db.query(Song).filter(Song.id == song_id).first()


def update_song(db: Session, song_id: int, song_data: SongUpdate) -> Optional[Song]:
    song = get_song(db, song_id)
    if song is None:
        return None

    updates = song_data.model_dump(exclude_unset=True)
    # Exclude explicit nulls to preserve partial-update semantics
    updates = {k: v for k, v in updates.items() if v is not None}
    for key, value in updates.items():
        setattr(song, key, value)

    db.add(song)
    db.commit()
    db.refresh(song)
    return song


def delete_song(db: Session, song_id: int) -> bool:
    song = get_song(db, song_id)
    if song is None:
        return False
    db.delete(song)
    db.commit()
    return True
