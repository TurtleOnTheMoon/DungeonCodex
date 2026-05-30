from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Auth ──────────────────────────────────────────────────────────────────────

class LoginRequest(BaseModel):
    user_id: str
    access_code: str


class LoginResponse(BaseModel):
    session_token: str
    expires_at: datetime
    display_name: str


class CreateUserRequest(BaseModel):
    user_id: str = Field(..., pattern=r"^[a-zA-Z0-9_]{1,16}$")
    display_name: str = Field(..., min_length=1, max_length=64)


class CreateUserResponse(BaseModel):
    user_id: str
    access_code: str
    message: str


class UserRecord(BaseModel):
    user_id: str
    display_name: str
    created_at: datetime
    last_seen_at: Optional[datetime]
    is_active: bool


# ── Leaderboard ───────────────────────────────────────────────────────────────

class ScoreSubmission(BaseModel):
    player_name: str = Field(..., min_length=1, max_length=64)
    locale: str
    race: str
    class_name: str = Field(..., alias="class")
    score: int = Field(..., ge=0)
    floor_reached: int = Field(..., ge=1, le=255)
    enemies_killed: int = Field(..., ge=0)
    boss_kills: int = Field(..., ge=0)
    gold_collected: int = Field(..., ge=0)
    turns_survived: int = Field(..., ge=0)
    death_cause: Optional[str] = None
    run_duration_s: int = Field(..., ge=0)

    model_config = {"populate_by_name": True}


class ScoreRecord(BaseModel):
    rank: int
    user_id: str
    player_name: str
    class_name: str
    race: str
    floor_reached: int
    score: int
    submitted_at: datetime


class LeaderboardResponse(BaseModel):
    available: bool
    scores: list[ScoreRecord] = []
    message: Optional[str] = None


# ── Content ───────────────────────────────────────────────────────────────────

class ContentRequest(BaseModel):
    event_type: str = Field(..., pattern=r"^(common|special)$")
    content_key: str
    locale: str = "en_US"
    seed: Optional[int] = None
    context: Optional[dict] = None


class ContentResponse(BaseModel):
    text: str
    generator: str       # "grammar" | "model" | "cache"
    locale: str
    cached: bool


# ── Dungeon ───────────────────────────────────────────────────────────────────

class DungeonRequest(BaseModel):
    seed: int
    floor: int = Field(..., ge=1)


class RoomData(BaseModel):
    id: int
    x: int
    y: int
    width: int
    height: int
    center: list[int]


class DungeonResponse(BaseModel):
    seed: int
    floor: int
    room_count: int
    rooms: list[RoomData]
    connections: list[list[int]]
    entrance: int
    exit_room: int
