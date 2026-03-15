# Automated Playlist Manager

## Overview

FastAPI backend that organizes songs into playlists automatically based on BPM, genre, and popularity rules; includes Spotify OAuth integration for importing saved tracks and exporting playlists.

| Layer           | Technology |
| --------------- | ---------- |
| Language        | Python 3   |
| Framework       | FastAPI    |
| ORM             | SQLAlchemy |
| Database (dev)  | SQLite     |
| Database (prod) | PostgreSQL |
| Deployment      | Railway    |

## Local Development Setup

1. Clone the repository
2. Navigate to `automated-playlist-manager/`
3. Create virtual environment: `python -m venv .venv`
4. Activate — Linux/macOS: `source .venv/bin/activate` / Windows: `.venv\Scripts\activate`
5. Install dependencies: `pip install -r requirements.txt`
6. Copy env file and fill in values:
    - Unix/macOS: `cp .env.example .env`
    - Windows: `copy .env.example .env`
7. Start the server: `uvicorn app.main:app --reload`
8. Open `http://localhost:8000/docs` for the interactive Swagger UI

## Environment Variables

| Variable                | Description                                         | Example                                  |
| ----------------------- | --------------------------------------------------- | ---------------------------------------- |
| `DATABASE_URL`          | SQLite (local) or PostgreSQL URL (prod)             | `sqlite:///./playlist.db`                |
| `SPOTIFY_CLIENT_ID`     | From Spotify Developer Dashboard                    | `abc123...`                              |
| `SPOTIFY_CLIENT_SECRET` | From Spotify Developer Dashboard                    | `secret...`                              |
| `SPOTIFY_REDIRECT_URI`  | Must match exactly what's registered in Spotify app | `http://localhost:8000/spotify/callback` |

## Spotify Setup

1. Go to `https://developer.spotify.com/dashboard`
2. Create a new app
3. Copy Client ID and Client Secret into your `.env`
4. In the Spotify app dashboard under **Redirect URIs**, add your redirect URI exactly (e.g., `http://localhost:8000/spotify/callback` for local, `https://your-app.railway.app/spotify/callback` for prod)
5. Authenticate: open `GET /spotify/login` in a browser — you will be redirected to Spotify
6. After approving, you are redirected back automatically and tokens are stored in the database

## API Endpoints Reference

| Method   | Endpoint                          | Description                            |
| -------- | --------------------------------- | -------------------------------------- |
| `POST`   | `/songs`                          | Add a song                             |
| `GET`    | `/songs`                          | List all songs                         |
| `GET`    | `/songs/{id}`                     | Get a song                             |
| `PUT`    | `/songs/{id}`                     | Update a song                          |
| `DELETE` | `/songs/{id}`                     | Delete a song                          |
| `GET`    | `/playlists`                      | List all playlists                     |
| `POST`   | `/playlists`                      | Create a user playlist                 |
| `GET`    | `/playlists/{id}`                 | Get playlist with songs                |
| `DELETE` | `/playlists/{id}`                 | Delete a user playlist                 |
| `POST`   | `/playlists/{id}/songs/{song_id}` | Add song to user playlist              |
| `DELETE` | `/playlists/{id}/songs/{song_id}` | Remove song from user playlist         |
| `POST`   | `/playlists/generate`             | Run the automation engine              |
| `GET`    | `/spotify/login`                  | Start Spotify OAuth flow               |
| `GET`    | `/spotify/callback`               | OAuth callback (handled automatically) |
| `POST`   | `/spotify/import`                 | Import saved Spotify tracks            |
| `POST`   | `/spotify/export/{playlist_id}`   | Export playlist to Spotify             |

## Playlist Automation Rules

> Trigger automation by calling `POST /playlists/generate`. Songs can match multiple rules.

| Rule            | Target Playlist   |
| --------------- | ----------------- |
| BPM > 120       | Workout Playlist  |
| BPM < 80        | Relax Playlist    |
| Popularity > 80 | Trending Playlist |
| Genre = Jazz    | Jazz Playlist     |

## Railway Deployment

1. Push your code to a GitHub repository
2. Go to `https://railway.app` and create a new project
3. Click **New Service → Deploy from GitHub Repo** and connect your repository
4. Add a **PostgreSQL** database service inside the same Railway project
5. Set the following environment variables in the Railway dashboard under your app service's **Variables** tab:
    - `DATABASE_URL` — Railway injects this automatically when PostgreSQL is linked; verify it appears
    - `SPOTIFY_CLIENT_ID` — from Spotify Developer Dashboard
    - `SPOTIFY_CLIENT_SECRET` — from Spotify Developer Dashboard
    - `SPOTIFY_REDIRECT_URI` — set to `https://your-railway-domain.railway.app/spotify/callback` (find your domain in the Railway service settings)
6. Railway detects the `Procfile` and starts the app automatically on each push
7. Visit `https://your-railway-domain.railway.app/docs` to verify the deployment

## Running Tests

```
python -m pytest tests/ -v
```

## Project Structure

```
automated-playlist-manager/
├── app/
│   ├── main.py              # FastAPI app entry point, startup events, router registration
│   ├── database/
│   │   └── database.py      # SQLAlchemy engine, session factory, Base declarative base
│   ├── models/
│   │   └── models.py        # ORM table definitions: Song, Playlist, PlaylistSong, SpotifyToken
│   ├── schemas/
│   │   └── schemas.py       # Pydantic request/response schemas
│   ├── routes/
│   │   ├── songs.py         # Song CRUD endpoints
│   │   ├── playlists.py     # Playlist management + automation trigger
│   │   └── spotify.py       # Spotify OAuth, import, export endpoints
│   └── services/
│       ├── song_service.py       # Song CRUD business logic
│       ├── playlist_service.py   # Playlist CRUD business logic
│       ├── automation_engine.py  # Hardcoded rule evaluation and playlist assignment
│       └── spotify_service.py    # Spotify API calls, token management
├── tests/                   # pytest integration tests
├── requirements.txt         # Python dependencies
├── Procfile                 # Railway/Heroku process declaration
├── railway.toml             # Railway build and deploy config
├── run.py                   # Local dev runner (alternative to uvicorn CLI)
└── .env.example             # Environment variable template
```
