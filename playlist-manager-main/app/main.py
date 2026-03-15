from fastapi import FastAPI

from app.database.database import Base, engine, SessionLocal
from app.models.models import Playlist

from app.routes import songs, playlists, spotify


app = FastAPI(
    title="Automated Playlist Manager",
    description="Backend REST API for managing songs and playlists with Spotify integration.",
)


@app.get("/", tags=["health"])
def root_health():
    # simple healthcheck endpoint for platform load balancers
    return {"status": "ok"}

# register routers
app.include_router(songs.router, prefix="/songs")
app.include_router(playlists.router, prefix="/playlists")
app.include_router(spotify.router, prefix="/spotify")


@app.on_event("startup")
def startup_event():
    # create tables
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        system_names = [
            "Workout Playlist",
            "Relax Playlist",
            "Trending Playlist",
            "Jazz Playlist",
        ]
        for name in system_names:
            existing = db.query(Playlist).filter_by(name=name).first()
            if existing is None:
                db.add(Playlist(name=name, type="system"))
        db.commit()
    finally:
        db.close()
