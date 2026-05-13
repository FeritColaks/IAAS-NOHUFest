from fastapi import APIRouter, Depends
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Game

router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.post("/close-games")
def close_games(db: Session = Depends(get_db)):
    db.execute(update(Game).values(is_active=False))
    db.commit()
    return {"success": True, "message": "Tum oyunlar kapatildi."}
