from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.services import get_leaderboard

router = APIRouter(prefix="/api/leaderboard", tags=["leaderboard"])


@router.get("")
def leaderboard(limit: int = 10, db: Session = Depends(get_db)):
    return {"items": get_leaderboard(db, limit=limit)}
