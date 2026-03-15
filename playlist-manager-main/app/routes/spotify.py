from fastapi import APIRouter, Depends
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.services.spotify_service import (
    get_auth_url,
    exchange_code_for_token,
    import_tracks,
    export_playlist,
)

router = APIRouter()


@router.get("/login")
def login(db: Session = Depends(get_db)):
    # redirect the client to Spotify authorization page
    auth_url = get_auth_url()
    return RedirectResponse(url=auth_url)


@router.get("/callback")
def callback(code: str, db: Session = Depends(get_db)):
    exchange_code_for_token(db, code)
    return {"message": "Authentication successful"}


@router.post("/import")
def import_route(db: Session = Depends(get_db)):
    result = import_tracks(db)
    return result


@router.post("/export/{playlist_id}")
def export_route(playlist_id: int, db: Session = Depends(get_db)):
    result = export_playlist(db, playlist_id)
    return result

