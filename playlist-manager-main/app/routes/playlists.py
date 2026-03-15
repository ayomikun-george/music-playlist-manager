from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.schemas import (
	PlaylistCreate,
	PlaylistResponse,
	PlaylistDetailResponse,
)
from app.services import playlist_service
from app.services import automation_engine


router = APIRouter()


@router.get("", response_model=list[PlaylistResponse])
def list_playlists(db: Session = Depends(get_db)):
	return playlist_service.get_playlists(db)


@router.post("/generate")
def generate_playlists(db: Session = Depends(get_db)):
	result = automation_engine.run_automation(db)
	return result


@router.post("", status_code=status.HTTP_201_CREATED, response_model=PlaylistResponse)
def create_playlist_endpoint(playlist_data: PlaylistCreate, db: Session = Depends(get_db)):
	playlist = playlist_service.create_playlist(db, playlist_data)
	return {
		"id": playlist.id,
		"name": playlist.name,
		"description": playlist.description,
		"type": playlist.type,
		"song_count": 0,
	}


@router.get("/{playlist_id}", response_model=PlaylistDetailResponse)
def get_playlist_endpoint(playlist_id: int, db: Session = Depends(get_db)):
	data = playlist_service.get_playlist_with_songs(db, playlist_id)
	if data is None:
		raise HTTPException(status_code=404, detail="Playlist not found")
	return data


@router.delete("/{playlist_id}")
def delete_playlist_endpoint(playlist_id: int, db: Session = Depends(get_db)):
	result = playlist_service.delete_playlist(db, playlist_id)
	if result == "system":
		raise HTTPException(status_code=403, detail="Cannot delete a system playlist")
	if result == "not_found":
		raise HTTPException(status_code=404, detail="Playlist not found")
	return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{playlist_id}/songs/{song_id}")
def add_song_to_playlist_endpoint(
	playlist_id: int, song_id: int, db: Session = Depends(get_db)
):
	result = playlist_service.add_song_to_playlist(db, playlist_id, song_id)
	if result == "system":
		raise HTTPException(status_code=403, detail="Cannot modify a system playlist")
	if result == "not_found":
		raise HTTPException(status_code=404, detail="Not found")
	# already_exists and added are both idempotent successes
	return Response(status_code=status.HTTP_200_OK)


@router.delete("/{playlist_id}/songs/{song_id}")
def remove_song_from_playlist_endpoint(playlist_id: int, song_id: int, db: Session = Depends(get_db)):
	result = playlist_service.remove_song_from_playlist(db, playlist_id, song_id)
	if result == "system":
		raise HTTPException(status_code=403, detail="Cannot modify a system playlist")
	if result == "not_found":
		raise HTTPException(status_code=404, detail="Not found")
	return Response(status_code=status.HTTP_204_NO_CONTENT)

