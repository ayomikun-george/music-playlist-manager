from typing import Dict, List

from sqlalchemy.orm import Session

from app.models.models import Playlist, PlaylistSong, Song


def run_automation(db: Session) -> Dict:
    # Fetch system playlists and map name -> id
    system_playlists = db.query(Playlist).filter(Playlist.type == "system").all()
    name_to_id = {p.name: p.id for p in system_playlists}
    system_ids: List[int] = [p.id for p in system_playlists]
    assignments: List[PlaylistSong] = []
    songs_evaluated = 0

    try:
        # Use a single transaction for delete + insert so we don't leave system playlists empty
        with db.begin():
            # Clear existing assignments for system playlists
            if system_ids:
                db.query(PlaylistSong).filter(PlaylistSong.playlist_id.in_(system_ids)).delete(
                    synchronize_session=False
                )

            # Fetch and evaluate songs inside the transaction
            songs = db.query(Song).all()
            songs_evaluated = len(songs)

            for song in songs:
                # Workout: bpm > 120
                if getattr(song, "bpm", None) is not None and song.bpm > 120:
                    pid = name_to_id.get("Workout Playlist")
                    if pid:
                        assignments.append(PlaylistSong(playlist_id=pid, song_id=song.id))

                # Relax: bpm < 80
                if getattr(song, "bpm", None) is not None and song.bpm < 80:
                    pid = name_to_id.get("Relax Playlist")
                    if pid:
                        assignments.append(PlaylistSong(playlist_id=pid, song_id=song.id))

                # Trending: popularity > 80
                if getattr(song, "popularity", None) is not None and song.popularity > 80:
                    pid = name_to_id.get("Trending Playlist")
                    if pid:
                        assignments.append(PlaylistSong(playlist_id=pid, song_id=song.id))

                # Jazz: genre == jazz
                if getattr(song, "genre", None) is not None and song.genre.lower() == "jazz":
                    pid = name_to_id.get("Jazz Playlist")
                    if pid:
                        assignments.append(PlaylistSong(playlist_id=pid, song_id=song.id))

            if assignments:
                db.add_all(assignments)
        # transaction commits here
    except Exception:
        # Ensure DB state is not left in a partially-applied state
        try:
            db.rollback()
        except Exception:
            pass
        raise

    return {"songs_evaluated": songs_evaluated, "assignments_made": len(assignments)}
