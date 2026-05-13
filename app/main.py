from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app.config import BASE_DIR
from app.database import Base, SessionLocal, engine
from app.routers import admin, auth, games, leaderboard, pages
from app.services import ensure_game_scores_schema, seed_games

app = FastAPI(title="NohuFest QR Oyunlari")


@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        ensure_game_scores_schema(db)
        seed_games(db)
app.mount("/static", StaticFiles(directory="app/static"), name="static")
app.mount("/media", StaticFiles(directory=str(BASE_DIR / "Görseller")), name="media")

app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(games.router)
app.include_router(leaderboard.router)
app.include_router(admin.router)
