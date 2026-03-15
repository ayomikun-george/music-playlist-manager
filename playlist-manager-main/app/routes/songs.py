from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.schemas import SongCreate, SongUpdate, SongResponse
from app.services.song_service import (
	create_song,
	get_songs,
	get_song,
	update_song,
	delete_song,
)


router = APIRouter()



@router.post("", status_code=status.HTTP_201_CREATED, response_model=SongResponse)
def create_song_endpoint(song_data: SongCreate, db: Session = Depends(get_db)):
	song = create_song(db, song_data)
	return song



@router.get("", response_model=list[SongResponse])
def list_songs(db: Session = Depends(get_db)):
	return get_songs(db)



@router.get("/{song_id}", response_model=SongResponse)
def get_song_endpoint(song_id: int, db: Session = Depends(get_db)):
	song = get_song(db, song_id)
	if song is None:
		raise HTTPException(status_code=404, detail="Song not found")
	return song



@router.put("/{song_id}", response_model=SongResponse)
def update_song_endpoint(song_id: int, song_data: SongUpdate, db: Session = Depends(get_db)):
	song = update_song(db, song_id, song_data)
	if song is None:
		raise HTTPException(status_code=404, detail="Song not found")
	return song



@router.delete("/{song_id}")
def delete_song_endpoint(song_id: int, db: Session = Depends(get_db)):
	ok = delete_song(db, song_id)
	if not ok:
		raise HTTPException(status_code=404, detail="Song not found")
	return Response(status_code=status.HTTP_204_NO_CONTENT)
