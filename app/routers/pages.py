from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import EVENT_TITLE, QR_ACCESS_COOKIE_NAME
from app.database import get_db
from app.models import Game
from app.services import build_qr_access_value, get_leaderboard, get_scheduled_game_code, has_valid_qr_access

router = APIRouter(tags=["pages"])
templates = Jinja2Templates(directory="app/templates")


@router.get("/", response_class=HTMLResponse)
def home(request: Request, db: Session = Depends(get_db)):
    scheduled_code = get_scheduled_game_code()
    return templates.TemplateResponse(
        "index.html",
        {
            "request": request,
            "event_title": EVENT_TITLE,
            "leaderboard": get_leaderboard(db),
            "scheduled_game_code": scheduled_code,
        },
    )


@router.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request, "event_title": EVENT_TITLE})


@router.get("/play/{code}", response_class=HTMLResponse)
def game_page(code: str, request: Request, db: Session = Depends(get_db)):
    normalized_code = code.upper()
    game = db.scalar(select(Game).where(Game.code == normalized_code))
    if not game:
        return templates.TemplateResponse(
            "result.html",
            {"request": request, "message": "Oyun bulunamadi.", "total_score": None},
            status_code=404,
        )
    if not has_valid_qr_access(request.cookies.get(QR_ACCESS_COOKIE_NAME), normalized_code):
        return templates.TemplateResponse(
            "result.html",
            {
                "request": request,
                "message": "Bu oyuna sadece bugunun gecerli QR kodunu okutarak erisebilirsiniz.",
                "total_score": None,
            },
            status_code=403,
        )
    if game.code == "QR4":
        return templates.TemplateResponse(
            "game_qr4.html",
            {"request": request, "event_title": EVENT_TITLE, "game": game},
        )
    return templates.TemplateResponse(
        "game.html",
        {"request": request, "event_title": EVENT_TITLE, "game": game},
    )


@router.get("/qr")
def qr_entry(request: Request):
    scheduled_code = get_scheduled_game_code()
    if not scheduled_code:
        return templates.TemplateResponse(
            "result.html",
            {
                "request": request,
                "message": "Bugun icin planlanmis bir oyun bulunmuyor. Lutfen etkinlik takvimindeki QR kodunu dogru gunde okutun.",
                "total_score": None,
            },
            status_code=404,
        )

    response = RedirectResponse(url=f"/play/{scheduled_code}", status_code=302)
    response.set_cookie(
        key=QR_ACCESS_COOKIE_NAME,
        value=build_qr_access_value(scheduled_code),
        httponly=True,
        samesite="lax",
        max_age=60 * 30,
        path="/",
    )
    return response


@router.get("/leaderboard", response_class=HTMLResponse)
def leaderboard_page(request: Request, db: Session = Depends(get_db)):
    return templates.TemplateResponse(
        "leaderboard.html",
        {
            "request": request,
            "event_title": EVENT_TITLE,
            "leaderboard": get_leaderboard(db, limit=100),
        },
    )
