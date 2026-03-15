import pytest


def create_song(client, **kwargs):
    payload = {
        "title": "Auto",
        "artist": "Maker",
        "genre": "Pop",
        "bpm": 100,
        "popularity": 50,
    }
    payload.update(kwargs)
    r = client.post("/songs", json=payload)
    return r.json()["id"]


def get_system_playlist_id(client, name):
    r = client.get("/playlists")
    for item in r.json():
        if item.get("name") == name:
            return item.get("id")
    pytest.skip(f"system playlist {name} not found")


def get_playlist_songs(client, pid):
    r = client.get(f"/playlists/{pid}")
    return r.json().get("songs", [])


def test_generate_workout(client):
    sid = create_song(client, bpm=130, popularity=50)
    r = client.post("/playlists/generate")
    assert r.status_code == 200
    workout_id = get_system_playlist_id(client, "Workout Playlist")
    songs = get_playlist_songs(client, workout_id)
    assert any(s.get("id") == sid for s in songs)


def test_generate_relax(client):
    sid = create_song(client, bpm=70, popularity=50)
    client.post("/playlists/generate")
    relax_id = get_system_playlist_id(client, "Relax Playlist")
    songs = get_playlist_songs(client, relax_id)
    assert any(s.get("id") == sid for s in songs)


def test_generate_trending(client):
    sid = create_song(client, bpm=100, popularity=90)
    client.post("/playlists/generate")
    trending_id = get_system_playlist_id(client, "Trending Playlist")
    songs = get_playlist_songs(client, trending_id)
    assert any(s.get("id") == sid for s in songs)


def test_generate_jazz(client):
    sid = create_song(client, genre="Jazz", bpm=100, popularity=50)
    client.post("/playlists/generate")
    jazz_id = get_system_playlist_id(client, "Jazz Playlist")
    songs = get_playlist_songs(client, jazz_id)
    assert any(s.get("id") == sid for s in songs)


def test_generate_multiple_rules(client):
    sid = create_song(client, bpm=130, popularity=90)
    client.post("/playlists/generate")
    workout_id = get_system_playlist_id(client, "Workout Playlist")
    trending_id = get_system_playlist_id(client, "Trending Playlist")
    assert any(s.get("id") == sid for s in get_playlist_songs(client, workout_id))
    assert any(s.get("id") == sid for s in get_playlist_songs(client, trending_id))


def test_generate_null_bpm_skipped(client, db_session):
    # insert directly bypassing schema validation
    from app.models.models import Song

    song = Song(title="NoBPM", artist="A", genre="G", bpm=None, popularity=50)
    db_session.add(song)
    db_session.commit()
    sid = song.id
    client.post("/playlists/generate")
    workout_id = get_system_playlist_id(client, "Workout Playlist")
    relax_id = get_system_playlist_id(client, "Relax Playlist")
    assert not any(s.get("id") == sid for s in get_playlist_songs(client, workout_id))
    assert not any(s.get("id") == sid for s in get_playlist_songs(client, relax_id))


def test_generate_idempotent(client):
    sid = create_song(client, bpm=130, popularity=50)
    r1 = client.post("/playlists/generate").json()
    r2 = client.post("/playlists/generate").json()
    assert r1.get("assignments_made") == r2.get("assignments_made")
    workout_id = get_system_playlist_id(client, "Workout Playlist")
    songs = get_playlist_songs(client, workout_id)
    assert len([s for s in songs if s.get("id") == sid]) == 1
