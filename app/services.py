from datetime import date, datetime, timedelta, timezone
import hashlib
import hmac
from secrets import token_urlsafe
from typing import Optional, Tuple

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.config import (
    PLAY_TOKEN_EXPIRE_MINUTES,
    QR_ACCESS_COOKIE_NAME,
    QR_ACCESS_SECRET,
    QR_SCHEDULE,
    SESSION_EXPIRE_HOURS,
)
from app.models import Game, GameScore, PlaySession, Player, PlayerSession

DEFAULT_GAMES = [
    {"code": "QR1", "name": "Bahce Refleksi", "description": "9 cukurdan rastgele cikan kostebeklere hizla dokun.", "max_score": 0},
    {"code": "QR2", "name": "Tohum Eslestirme", "description": "Tohum kartlarini dogru sekilde eslestir.", "max_score": 100},
    {"code": "QR3", "name": "Ciftlik Quiz", "description": "Tarim temali hizli bilgi yarismasi.", "max_score": 100},
    {"code": "QR4", "name": "Tarim Tuccari", "description": "Tohum al, sezonu ilerlet ve hasadi satarak en iyi bakiyeye ulas.", "max_score": 100},
]
QR4_DAILY_PLAY_LIMIT = 2


def utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def seed_games(db: Session) -> None:
    existing_games = {game.code: game for game in db.scalars(select(Game)).all()}
    for game_data in DEFAULT_GAMES:
        existing_game = existing_games.get(game_data["code"])
        if existing_game:
            existing_game.name = game_data["name"]
            existing_game.description = game_data["description"]
            existing_game.max_score = game_data["max_score"]
            continue
        db.add(Game(**game_data))
    db.commit()


def ensure_game_scores_schema(db: Session) -> None:
    bind = db.get_bind()
    if bind.dialect.name != "sqlite":
        return

    indexes = db.execute(text("PRAGMA index_list('game_scores')")).mappings().all()
    has_unique_player_game = False

    for index in indexes:
        if not index.get("unique"):
            continue
        columns = db.execute(text(f"PRAGMA index_info('{index['name']}')")).mappings().all()
        column_names = [column["name"] for column in columns]
        if column_names == ["player_id", "game_id"]:
            has_unique_player_game = True
            break

    if not has_unique_player_game:
        return

    db.execute(text("PRAGMA foreign_keys=OFF"))
    try:
        db.execute(
            text(
                """
                CREATE TABLE game_scores_new (
                    id INTEGER NOT NULL PRIMARY KEY,
                    player_id INTEGER NOT NULL,
                    game_id INTEGER NOT NULL,
                    score INTEGER NOT NULL,
                    played_at DATETIME NOT NULL,
                    FOREIGN KEY(player_id) REFERENCES players (id),
                    FOREIGN KEY(game_id) REFERENCES games (id)
                )
                """
            )
        )
        db.execute(
            text(
                """
                INSERT INTO game_scores_new (id, player_id, game_id, score, played_at)
                SELECT id, player_id, game_id, score, played_at
                FROM game_scores
                """
            )
        )
        db.execute(text("DROP TABLE game_scores"))
        db.execute(text("ALTER TABLE game_scores_new RENAME TO game_scores"))
        db.execute(text("CREATE INDEX IF NOT EXISTS ix_game_scores_id ON game_scores (id)"))
        db.commit()
    finally:
        db.execute(text("PRAGMA foreign_keys=ON"))


def get_today_window() -> Tuple[datetime, datetime]:
    now = utcnow()
    start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    return start, start + timedelta(days=1)


def get_scheduled_game_code(target_date: Optional[date] = None) -> Optional[str]:
    lookup_date = target_date or datetime.now().date()
    return QR_SCHEDULE.get(lookup_date.isoformat())


def build_qr_access_value(game_code: str, target_date: Optional[date] = None) -> str:
    qr_date = target_date or datetime.now().date()
    payload = f"{game_code.upper()}|{qr_date.isoformat()}"
    signature = hmac.new(QR_ACCESS_SECRET.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}|{signature}"


def parse_qr_access_value(value: Optional[str]) -> Tuple[Optional[str], Optional[str]]:
    if not value:
        return None, None

    parts = value.split("|")
    if len(parts) != 3:
        return None, None

    game_code, target_date, signature = parts
    payload = f"{game_code}|{target_date}"
    expected_signature = hmac.new(
        QR_ACCESS_SECRET.encode("utf-8"),
        payload.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        return None, None
    return game_code, target_date


def has_valid_qr_access(access_value: Optional[str], game_code: str) -> bool:
    cookie_game_code, cookie_date = parse_qr_access_value(access_value)
    scheduled_code = get_scheduled_game_code()
    today = datetime.now().date().isoformat()
    return (
        cookie_game_code == game_code.upper()
        and cookie_date == today
        and scheduled_code == game_code.upper()
    )


def get_player_by_identity(db: Session, student_no: Optional[str], email: Optional[str]) -> Optional[Player]:
    if student_no:
        player = db.scalar(select(Player).where(Player.student_no == student_no))
        if player:
            return player
    if email:
        player = db.scalar(select(Player).where(Player.email == email))
        if player:
            return player
    return None


def login_or_register(db: Session, username: str, student_no: Optional[str], email: Optional[str]):
    if not student_no and not email:
        raise ValueError("Ogrenci numarasi veya e-posta zorunludur.")

    player = get_player_by_identity(db, student_no, email)
    if player is None:
        player = Player(username=username, student_no=student_no, email=email)
        db.add(player)
        db.commit()
        db.refresh(player)
    else:
        player.username = username
        if student_no and not player.student_no:
            player.student_no = student_no
        if email and not player.email:
            player.email = email
        db.commit()

    session = PlayerSession(
        player_id=player.id,
        session_token=token_urlsafe(32),
        expires_at=utcnow() + timedelta(hours=SESSION_EXPIRE_HOURS),
    )
    db.add(session)
    db.commit()
    return player, session


def get_valid_session(db: Session, session_token: str) -> Optional[PlayerSession]:
    session = db.scalar(select(PlayerSession).where(PlayerSession.session_token == session_token))
    if session is None or session.expires_at < utcnow():
        return None
    return session


def get_game_by_code(db: Session, code: str) -> Optional[Game]:
    return db.scalar(select(Game).where(Game.code == code.upper()))


def has_played_game(db: Session, player_id: int, game_id: int) -> bool:
    return (
        db.scalar(select(GameScore).where(GameScore.player_id == player_id, GameScore.game_id == game_id))
        is not None
    )


def get_today_game_count(db: Session, player_id: int, game_id: int) -> int:
    start, end = get_today_window()
    count = db.scalar(
        select(func.count(GameScore.id)).where(
            GameScore.player_id == player_id,
            GameScore.game_id == game_id,
            GameScore.played_at >= start,
            GameScore.played_at < end,
        )
    )
    return int(count or 0)


def has_remaining_attempts(db: Session, player_id: int, game: Game) -> bool:
    if game.code == "QR4":
        return get_today_game_count(db, player_id, game.id) < QR4_DAILY_PLAY_LIMIT
    return not has_played_game(db, player_id, game.id)


def start_game_session(db: Session, player_id: int, game: Game) -> Tuple[bool, str, Optional[PlaySession]]:
    if not game.is_active:
        return False, "Bu oyun su anda aktif degil.", None
    if not has_remaining_attempts(db, player_id, game):
        if game.code == "QR4":
            return False, "Hasat Sepeti oyununu bugun en fazla 2 kez oynayabilirsiniz.", None
        return False, "Bu oyunu daha once oynadiniz.", None

    play_session = PlaySession(
        player_id=player_id,
        game_id=game.id,
        play_token=token_urlsafe(24),
        expires_at=utcnow() + timedelta(minutes=PLAY_TOKEN_EXPIRE_MINUTES),
    )
    db.add(play_session)
    db.commit()
    db.refresh(play_session)
    return True, "Oyun baslatildi.", play_session


def submit_score(db: Session, player_id: int, game: Game, play_token: str, score: int) -> Tuple[bool, str, int]:
    if score < 0:
        return False, "Skor negatif olamaz.", 0
    if game.max_score > 0 and score > game.max_score:
        score = game.max_score
    if game.code == "QR4":
        if get_today_game_count(db, player_id, game.id) >= QR4_DAILY_PLAY_LIMIT:
            return False, "Hasat Sepeti icin bugunku 2 oyun hakkiniz doldu.", 0
    elif has_played_game(db, player_id, game.id):
        return False, "Bu oyun icin skor zaten kayitli.", 0

    play_session = db.scalar(select(PlaySession).where(PlaySession.play_token == play_token))
    if play_session is None or play_session.player_id != player_id or play_session.game_id != game.id:
        return False, "Gecersiz oyun oturumu.", 0
    if play_session.is_used:
        return False, "Bu oyun oturumu zaten kullanildi.", 0
    if play_session.expires_at < utcnow():
        return False, "Oyun oturumu suresi doldu.", 0

    play_session.is_used = True
    db.add(GameScore(player_id=player_id, game_id=game.id, score=score))
    db.commit()
    total_score = db.scalar(
        select(func.coalesce(func.sum(GameScore.score), 0)).where(GameScore.player_id == player_id)
    )
    return True, "Skor kaydedildi.", int(total_score or 0)


def get_player_total_score(db: Session, player_id: int) -> int:
    total = db.scalar(select(func.coalesce(func.sum(GameScore.score), 0)).where(GameScore.player_id == player_id))
    return int(total or 0)


def get_completed_games(db: Session, player_id: int):
    query = (
        select(Game.code, Game.name, GameScore.score, GameScore.played_at)
        .join(GameScore, GameScore.game_id == Game.id)
        .where(GameScore.player_id == player_id)
        .order_by(GameScore.played_at.desc())
    )
    return [
        {
            "code": row.code,
            "name": row.name,
            "score": int(row.score),
            "played_at": row.played_at.isoformat(),
        }
        for row in db.execute(query).all()
    ]


def get_leaderboard(db: Session, limit: int = 10):
    query = (
        select(
            Player.id,
            Player.username,
            func.coalesce(func.sum(GameScore.score), 0).label("total_score"),
        )
        .outerjoin(GameScore, GameScore.player_id == Player.id)
        .group_by(Player.id, Player.username)
        .order_by(func.coalesce(func.sum(GameScore.score), 0).desc(), Player.created_at.asc())
        .limit(limit)
    )
    return [
        {"player_id": row.id, "username": row.username, "total_score": int(row.total_score)}
        for row in db.execute(query).all()
    ]
