import pytest


def test_create_song(client):
    payload = {
        "title": "Test Song",
        "artist": "Artist",
        "genre": "Pop",
        "bpm": 130,
        "popularity": 70,
    }
    r = client.post("/songs", json=payload)
    assert r.status_code == 201
    data = r.json()
    assert isinstance(data.get("id"), int)
    assert isinstance(data.get("created_at"), str)


def test_create_song_missing_field(client):
    payload = {"title": "Test Song", "artist": "Artist", "genre": "Pop"}
    r = client.post("/songs", json=payload)
    assert r.status_code == 422


def test_list_songs_empty(client):
    r = client.get("/songs")
    assert r.status_code == 200
    assert r.json() == []


def test_list_songs(client):
    # create one song
    payload = {
        "title": "A",
        "artist": "B",
        "genre": "C",
        "bpm": 100,
        "popularity": 50,
    }
    client.post("/songs", json=payload)
    r = client.get("/songs")
    assert r.status_code == 200
    assert len(r.json()) == 1


def test_get_song(client):
    payload = {
        "title": "Foo",
        "artist": "Bar",
        "genre": "Jazz",
        "bpm": 120,
        "popularity": 60,
    }
    r = client.post("/songs", json=payload)
    sid = r.json()["id"]
    r2 = client.get(f"/songs/{sid}")
    assert r2.status_code == 200
    assert r2.json()["title"] == "Foo"


def test_get_song_not_found(client):
    r = client.get("/songs/9999")
    assert r.status_code == 404


def test_update_song(client):
    payload = {
        "title": "X",
        "artist": "Y",
        "genre": "Z",
        "bpm": 100,
        "popularity": 50,
    }
    r = client.post("/songs", json=payload)
    sid = r.json()["id"]
    r2 = client.put(f"/songs/{sid}", json={"bpm": 150})
    assert r2.status_code == 200
    assert r2.json()["bpm"] == 150


def test_delete_song(client):
    payload = {
        "title": "Del",
        "artist": "Art",
        "genre": "Pop",
        "bpm": 90,
        "popularity": 40,
    }
    r = client.post("/songs", json=payload)
    sid = r.json()["id"]
    r2 = client.delete(f"/songs/{sid}")
    assert r2.status_code == 204


def test_delete_song_cascade(client):
    # create song
    payload = {
        "title": "Cascade",
        "artist": "One",
        "genre": "Rock",
        "bpm": 110,
        "popularity": 55,
    }
    r = client.post("/songs", json=payload)
    sid = r.json()["id"]
    # create user playlist
    r2 = client.post("/playlists", json={"name": "User123"})
    pid = r2.json()["id"]
    # add song to playlist
    client.post(f"/playlists/{pid}/songs/{sid}")
    # delete song
    client.delete(f"/songs/{sid}")
    # verify playlist has no songs
    r3 = client.get(f"/playlists/{pid}")
    assert r3.status_code == 200
    assert r3.json().get("songs") == []
