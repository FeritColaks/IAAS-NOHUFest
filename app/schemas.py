import re
from typing import Dict, Optional

from pydantic import BaseModel, validator


class AuthRequest(BaseModel):
    username: str
    student_no: Optional[str] = None
    email: Optional[str] = None

    @validator("username")
    def validate_username(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("Kullanici adi en az 2 karakter olmalidir.")
        return value

    @validator("student_no")
    def normalize_student_no(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip()
        return value or None

    @validator("email")
    def normalize_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        value = value.strip().lower()
        if value and not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", value):
            raise ValueError("Gecerli bir e-posta giriniz.")
        return value or None


class AuthResponse(BaseModel):
    player_id: int
    username: str
    session_token: str


class StartGameRequest(BaseModel):
    session_token: str


class StartGameResponse(BaseModel):
    allowed: bool
    message: str
    play_token: Optional[str] = None
    game: Optional[Dict[str, object]] = None


class SubmitScoreRequest(BaseModel):
    session_token: str
    play_token: str
    score: int


class SubmitScoreResponse(BaseModel):
    success: bool
    score: int
    total_score: int
    message: str
