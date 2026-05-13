from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AuthRequest, AuthResponse
from app.services import get_completed_games, get_player_total_score, get_valid_session, login_or_register

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login-or-register", response_model=AuthResponse)
def login(payload: AuthRequest, db: Session = Depends(get_db)):
    try:
        player, session = login_or_register(db, payload.username, payload.student_no, payload.email)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return AuthResponse(
        player_id=player.id,
        username=player.username,
        session_token=session.session_token,
    )


@router.get("/me")
def me(session_token: str, db: Session = Depends(get_db)):
    session = get_valid_session(db, session_token)
    if not session:
        raise HTTPException(status_code=401, detail="Gecersiz oturum.")

    player = session.player
    return {
        "player_id": player.id,
        "username": player.username,
        "total_score": get_player_total_score(db, player.id),
        "completed_games": get_completed_games(db, player.id),
    }
