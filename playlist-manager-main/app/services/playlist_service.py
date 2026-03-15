from typing import List, Optional, Dict

from sqlalchemy.orm import Session

from app.models.models import Playlist, PlaylistSong, Song
from app.schemas.schemas import PlaylistCreate


def get_playlists(db: Session) -> List[Dict]:
    playlists = db.query(Playlist).all()
    results: List[Dict] = []
    for p in playlists:
        count = (
            db.query(PlaylistSong)
            .filter(PlaylistSong.playlist_id == p.id)
            .count()
        )
        results.append(
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "type": p.type,
                "song_count": count,
            }
        )
    return results


def create_playlist(db: Session, playlist_data: PlaylistCreate) -> Playlist:
    playlist = Playlist(
        name=playlist_data.name, description=playlist_data.description, type="user"
    )
    db.add(playlist)
    db.commit()
    db.refresh(playlist)
    return playlist


def get_playlist_with_songs(db: Session, playlist_id: int) -> Optional[Dict]:
    playlist = db.query(Playlist).filter(Playlist.id == playlist_id).first()
    if playlist is None:
        return None

    songs = (
        db.query(Song)
        .join(PlaylistSong, PlaylistSong.song_id == Song.id)
        .filter(PlaylistSong.playlist_id == playlist_id)
        .all()
    )

    return {
        "id": playlist.id,
        "name": playlist.name,
        "description": playlist.description,
        "type": playlist.type,
        "songs": songs,
    }


def delete_playlist(db: Session, playlist_id: int) -> Optional[str]:
    playlist = db.query(Playlist).filter(Playlist.id == playlist_id).first()
    if playlist is None:
        return "not_found"
    if playlist.type == "system":
        return "system"

    db.delete(playlist)
    db.commit()
    return "deleted"


def add_song_to_playlist(db: Session, playlist_id: int, song_id: int) -> str:
    playlist = db.query(Playlist).filter(Playlist.id == playlist_id).first()
    if playlist is None:
        return "not_found"
    if playlist.type == "system":
        return "system"

    song = db.query(Song).filter(Song.id == song_id).first()
    if song is None:
        return "not_found"

    existing = (
        db.query(PlaylistSong)
        .filter_by(playlist_id=playlist_id, song_id=song_id)
        .first()
    )
    if existing is not None:
        return "already_exists"

    ps = PlaylistSong(playlist_id=playlist_id, song_id=song_id)
    db.add(ps)
    db.commit()
    return "added"


def remove_song_from_playlist(db: Session, playlist_id: int, song_id: int) -> str:
    # Ensure playlist exists and is not a system playlist before removing
    playlist = db.query(Playlist).filter(Playlist.id == playlist_id).first()
    if playlist is None:
        return "not_found"
    if playlist.type == "system":
        return "system"

    row = (
        db.query(PlaylistSong)
        .filter_by(playlist_id=playlist_id, song_id=song_id)
        .first()
    )
    if row is None:
        return "not_found"
    db.delete(row)
    db.commit()
    return "removed"
