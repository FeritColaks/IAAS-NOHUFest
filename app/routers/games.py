from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from app.config import QR_ACCESS_COOKIE_NAME
from app.database import get_db
from app.schemas import StartGameRequest, StartGameResponse, SubmitScoreRequest, SubmitScoreResponse
from app.services import (
    get_game_by_code,
    get_player_total_score,
    get_valid_session,
    has_valid_qr_access,
    start_game_session,
    submit_score,
)

router = APIRouter(prefix="/api/games", tags=["games"])


@router.get("/{code}")
def get_game(code: str, db: Session = Depends(get_db)):
    game = get_game_by_code(db, code)
    if not game:
        raise HTTPException(status_code=404, detail="Oyun bulunamadi.")

    return {
        "code": game.code,
        "name": game.name,
        "description": game.description,
        "is_active": game.is_active,
        "max_score": game.max_score,
    }


@router.post("/{code}/start", response_model=StartGameResponse)
def start_game(code: str, payload: StartGameRequest, request: Request, db: Session = Depends(get_db)):
    session = get_valid_session(db, payload.session_token)
    if not session:
        raise HTTPException(status_code=401, detail="Gecersiz oturum.")

    normalized_code = code.upper()
    if not has_valid_qr_access(request.cookies.get(QR_ACCESS_COOKIE_NAME), normalized_code):
        raise HTTPException(status_code=403, detail="Bu oyun sadece bugunun gecerli QR kodu ile baslatilabilir.")

    game = get_game_by_code(db, normalized_code)
    if not game:
        raise HTTPException(status_code=404, detail="Oyun bulunamadi.")

    allowed, message, play_session = start_game_session(db, session.player_id, game)
    return StartGameResponse(
        allowed=allowed,
        message=message,
        play_token=play_session.play_token if play_session else None,
        game={"code": game.code, "name": game.name, "max_score": game.max_score},
    )


@router.post("/{code}/submit-score", response_model=SubmitScoreResponse)
def finish_game(code: str, payload: SubmitScoreRequest, db: Session = Depends(get_db)):
    session = get_valid_session(db, payload.session_token)
    if not session:
        raise HTTPException(status_code=401, detail="Gecersiz oturum.")

    game = get_game_by_code(db, code)
    if not game:
        raise HTTPException(status_code=404, detail="Oyun bulunamadi.")

    success, message, total_score = submit_score(db, session.player_id, game, payload.play_token, payload.score)
    if not success:
        raise HTTPException(status_code=400, detail=message)

    final_score = min(payload.score, game.max_score) if game.max_score > 0 else payload.score

    return SubmitScoreResponse(
        success=True,
        score=final_score,
        total_score=total_score or get_player_total_score(db, session.player_id),
        message=message,
    )
