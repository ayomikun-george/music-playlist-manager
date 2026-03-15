import os
import urllib.parse
from datetime import datetime, timedelta

import requests
from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models.models import Song, SpotifyToken, Playlist, PlaylistSong

# Module-level constants loaded from environment
SPOTIFY_CLIENT_ID = os.getenv("SPOTIFY_CLIENT_ID")
SPOTIFY_CLIENT_SECRET = os.getenv("SPOTIFY_CLIENT_SECRET")
SPOTIFY_REDIRECT_URI = os.getenv("SPOTIFY_REDIRECT_URI")

SPOTIFY_AUTH_URL = "https://accounts.spotify.com/authorize"
SPOTIFY_TOKEN_URL = "https://accounts.spotify.com/api/token"
SPOTIFY_API_BASE = "https://api.spotify.com/v1"
SCOPES = "user-library-read playlist-modify-public playlist-modify-private"


def _spotify_request(method: str, url: str, token: str, **kwargs) -> requests.Response:
    """Internal helper to perform authenticated Spotify requests.

    Raises HTTPException if the Spotify API responds with an error or the
    token is invalid/expired.
    """
    headers = kwargs.pop("headers", {})
    headers["Authorization"] = f"Bearer {token}"
    response = requests.request(method, url, headers=headers, **kwargs)
    if response.status_code == 401:
        raise HTTPException(status_code=401, detail="Spotify token invalid or expired")
    if not response.ok:
        # non-2xx
        raise HTTPException(status_code=502, detail="Spotify API error")
    return response


def get_auth_url() -> str:
    params = {
        "client_id": SPOTIFY_CLIENT_ID,
        "response_type": "code",
        "redirect_uri": SPOTIFY_REDIRECT_URI,
        "scope": SCOPES,
    }
    query_string = urllib.parse.urlencode(params)
    return f"{SPOTIFY_AUTH_URL}?{query_string}"


def _spotify_request_with_token(db: Session, method: str, url: str, **kwargs) -> requests.Response:
    """Helper that ensures a fresh valid token is obtained before making a Spotify call.

    Every time an outbound Spotify request is made this helper will fetch/refresh the
    token from the database (via :func:`get_valid_token`).  If no token is available we
    raise a 401 so callers don't have to duplicate that logic.  The fresh token is then
    passed through to :func:`_spotify_request`.
    """
    token = get_valid_token(db)
    if token is None:
        # callers expect AuthenticationException when token cannot be found
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
    return _spotify_request(method, url, token, **kwargs)


def exchange_code_for_token(db: Session, code: str) -> dict:
    data = {
        "grant_type": "authorization_code",
        "code": code,
        "redirect_uri": SPOTIFY_REDIRECT_URI,
        "client_id": SPOTIFY_CLIENT_ID,
        "client_secret": SPOTIFY_CLIENT_SECRET,
    }
    resp = requests.post(SPOTIFY_TOKEN_URL, data=data)
    if not resp.ok:
        raise HTTPException(status_code=502, detail="Spotify token exchange failed")
    token_data = resp.json()
    access_token = token_data.get("access_token")
    refresh_token = token_data.get("refresh_token")
    expires_in = token_data.get("expires_in")
    if access_token is None or refresh_token is None or expires_in is None:
        raise HTTPException(status_code=502, detail="Invalid token response from Spotify")

    expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
    existing = db.query(SpotifyToken).filter(SpotifyToken.id == 1).first()
    if existing:
        existing.access_token = access_token
        existing.refresh_token = refresh_token
        existing.expires_at = expires_at
    else:
        new = SpotifyToken(
            id=1,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_at=expires_at,
        )
        db.add(new)
    db.commit()
    return token_data


def get_valid_token(db: Session) -> str | None:
    token_row = db.query(SpotifyToken).filter(SpotifyToken.id == 1).first()
    if token_row is None:
        return None
    if token_row.expires_at > datetime.utcnow():
        return token_row.access_token
    # attempt refresh
    data = {
        "grant_type": "refresh_token",
        "refresh_token": token_row.refresh_token,
        "client_id": SPOTIFY_CLIENT_ID,
        "client_secret": SPOTIFY_CLIENT_SECRET,
    }
    resp = requests.post(SPOTIFY_TOKEN_URL, data=data)
    if not resp.ok:
        return None
    token_data = resp.json()
    access_token = token_data.get("access_token")
    expires_in = token_data.get("expires_in")
    if access_token is None or expires_in is None:
        return None
    token_row.access_token = access_token
    token_row.expires_at = datetime.utcnow() + timedelta(seconds=expires_in)
    db.commit()
    return access_token


def create_song_from_import(db: Session, title: str, artist: str, spotify_id: str) -> Song:
    song = Song(
        title=title,
        artist=artist,
        genre="",
        bpm=None,
        popularity=None,
        spotify_id=spotify_id,
    )
    db.add(song)
    db.commit()
    db.refresh(song)
    return song


def import_tracks(db: Session) -> dict:
    # Ensure we have a valid token before starting; subsequent pagination requests
    # will also recheck through `_spotify_request_with_token`.
    if get_valid_token(db) is None:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
    imported = 0
    skipped = 0
    url = f"{SPOTIFY_API_BASE}/me/tracks?limit=50"
    while url:
        # refresh or re-read token before every call
        resp = _spotify_request_with_token(db, "GET", url)
        payload = resp.json()
        for item in payload.get("items", []):
            track = item.get("track") or {}
            title = track.get("name")
            artists = track.get("artists") or []
            artist_name = artists[0].get("name") if artists else ""
            spotify_id = track.get("uri")
            if not title or not artist_name or not spotify_id:
                # skip malformed
                skipped += 1
                continue
            # duplicate check
            exists = (
                db.query(Song)
                .filter(Song.title == title, Song.artist == artist_name)
                .first()
            )
            if exists:
                skipped += 1
                continue
            create_song_from_import(db, title, artist_name, spotify_id)
            imported += 1
        url = payload.get("next")
    return {"imported": imported, "skipped": skipped}


def export_playlist(db: Session, playlist_id: int) -> dict:
    if get_valid_token(db) is None:
        raise HTTPException(status_code=401, detail="Not authenticated with Spotify")
    playlist = db.query(Playlist).filter(Playlist.id == playlist_id).first()
    if playlist is None:
        raise HTTPException(status_code=404, detail="Playlist not found")
    # get spotify user id (token refreshed per call)
    me = _spotify_request_with_token(db, "GET", f"{SPOTIFY_API_BASE}/me").json()
    user_id = me.get("id")
    songs = (
        db.query(Song)
        .join(PlaylistSong, PlaylistSong.song_id == Song.id)
        .filter(PlaylistSong.playlist_id == playlist_id)
        .all()
    )
    exportable = [s for s in songs if s.spotify_id]
    skipped_songs = [s for s in songs if not s.spotify_id]
    # create spotify playlist
    new_playlist = _spotify_request_with_token(
        db,
        "POST",
        f"{SPOTIFY_API_BASE}/users/{user_id}/playlists",
        json={"name": playlist.name, "public": False},
    ).json()
    if exportable:
        _spotify_request_with_token(
            db,
            "POST",
            f"{SPOTIFY_API_BASE}/playlists/{new_playlist.get('id')}/tracks",
            json={"uris": [s.spotify_id for s in exportable]},
        )
    return {
        "spotify_playlist_url": new_playlist.get("external_urls", {}).get("spotify"),
        "exported": len(exportable),
        "skipped": len(skipped_songs),
    }
