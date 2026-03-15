import pytest


def test_login_redirects(client):
    # use shared client fixture; control redirect per-request
    r = client.get("/spotify/login", follow_redirects=False)
    assert r.status_code in (302, 307)
    assert "Location" in r.headers
    assert r.headers["Location"].startswith("https://accounts.spotify.com/authorize")


def test_import_no_token(client):
    r = client.post("/spotify/import")
    assert r.status_code == 401


def test_export_no_token(client):
    r = client.post("/spotify/export/1")
    assert r.status_code == 401
