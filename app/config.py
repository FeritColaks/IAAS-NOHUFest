from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
DATABASE_URL = f"sqlite:///{(DATA_DIR / 'app.db').as_posix()}"
SESSION_EXPIRE_HOURS = 72
PLAY_TOKEN_EXPIRE_MINUTES = 15
EVENT_TITLE = "NohuFest Oyun Etkinligi"
QR_ACCESS_COOKIE_NAME = "qr_access"
QR_ACCESS_SECRET = "nohufest-qr-access-2026"
QR_SCHEDULE = {
    "2026-05-13": "QR1",
    "2026-05-14": "QR2",
    "2026-05-15": "QR3",
}
