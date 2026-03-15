import pytest


def get_system_playlist_id(client):
    r = client.get("/playlists")
    assert r.status_code == 200
    for item in r.json():
        if item.get("type") == "system":
            return item.get("id")
    pytest.skip("no system playlist found")


def test_list_playlists(client):
    r = client.get("/playlists")
    assert r.status_code == 200
    data = r.json()
    assert len(data) == 4
    assert all(item.get("type") == "system" for item in data)


def test_create_user_playlist(client):
    r = client.post("/playlists", json={"name": "My Playlist"})
    assert r.status_code == 201
    assert r.json().get("type") == "user"


def test_delete_user_playlist(client):
    r = client.post("/playlists", json={"name": "ToDelete"})
    pid = r.json()["id"]
    r2 = client.delete(f"/playlists/{pid}")
    assert r2.status_code == 204


def test_delete_system_playlist(client):
    sys_id = get_system_playlist_id(client)
    r = client.delete(f"/playlists/{sys_id}")
    assert r.status_code == 403


def test_add_song_to_user_playlist(client):
    # create song
    song = client.post("/songs", json={
        "title": "S",
        "artist": "A",
        "genre": "G",
        "bpm": 100,
        "popularity": 50,
    }).json()
    sid = song["id"]
    # create playlist
    pl = client.post("/playlists", json={"name": "U"}).json()
    pid = pl["id"]
    r = client.post(f"/playlists/{pid}/songs/{sid}")
    assert r.status_code == 200


def test_add_song_to_system_playlist(client):
    song = client.post("/songs", json={
        "title": "SysS",
        "artist": "Art",
        "genre": "G",
        "bpm": 100,
        "popularity": 50,
    }).json()
    sid = song["id"]
    sys_id = get_system_playlist_id(client)
    r = client.post(f"/playlists/{sys_id}/songs/{sid}")
    assert r.status_code == 403


def test_remove_song_from_system_playlist(client):
    song = client.post("/songs", json={
        "title": "SysS",
        "artist": "Art",
        "genre": "G",
        "bpm": 100,
        "popularity": 50,
    }).json()
    sid = song["id"]
    sys_id = get_system_playlist_id(client)
    r = client.delete(f"/playlists/{sys_id}/songs/{sid}")
    assert r.status_code == 403


def test_get_playlist_detail(client):
    pl = client.post("/playlists", json={"name": "Detail"}).json()
    pid = pl["id"]
    song = client.post("/songs", json={
        "title": "Det",
        "artist": "A",
        "genre": "G",
        "bpm": 100,
        "popularity": 50,
    }).json()
    sid = song["id"]
    client.post(f"/playlists/{pid}/songs/{sid}")
    r = client.get(f"/playlists/{pid}")
    assert r.status_code == 200
    assert len(r.json().get("songs", [])) == 1
