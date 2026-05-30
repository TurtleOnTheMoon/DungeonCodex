import logging
import random
from dataclasses import dataclass, field
from fastapi import APIRouter, Depends
from auth import get_current_user
from models import DungeonRequest, DungeonResponse, RoomData

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/dungeon", tags=["dungeon"])


@dataclass
class Room:
    x: int
    y: int
    width: int
    height: int

    def center(self) -> list[int]:
        return [self.x + self.width // 2, self.y + self.height // 2]

    def overlaps(self, other: "Room", padding: int = 1) -> bool:
        return (
            self.x - padding < other.x + other.width
            and self.x + self.width + padding > other.x
            and self.y - padding < other.y + other.height
            and self.y + self.height + padding > other.y
        )


def _generate_layout(seed: int, floor: int) -> dict:
    rng = random.Random(seed + floor * 1_000)
    map_w, map_h = 50, 50
    target_rooms = min(6 + floor, 14)
    rooms: list[Room] = []
    attempts = 0

    logger.debug(
        "BSP dungeon generation seed=%d floor=%d target_rooms=%d",
        seed, floor, target_rooms,
    )

    while len(rooms) < target_rooms and attempts < 200:
        attempts += 1
        w = rng.randint(4, 10)
        h = rng.randint(3, 8)
        x = rng.randint(1, map_w - w - 1)
        y = rng.randint(1, map_h - h - 1)
        candidate = Room(x, y, w, h)
        if not any(candidate.overlaps(r) for r in rooms):
            rooms.append(candidate)

    logger.debug(
        "Dungeon placed %d rooms in %d attempts seed=%d floor=%d",
        len(rooms), attempts, seed, floor,
    )

    connections = [[i, i + 1] for i in range(len(rooms) - 1)]

    return {
        "seed": seed,
        "floor": floor,
        "room_count": len(rooms),
        "rooms": [
            RoomData(id=i, x=r.x, y=r.y, width=r.width, height=r.height, center=r.center())
            for i, r in enumerate(rooms)
        ],
        "connections": connections,
        "entrance": 0,
        "exit_room": len(rooms) - 1,
    }


@router.post("/generate", response_model=DungeonResponse)
async def generate_dungeon(
    body: DungeonRequest,
    user_id: str = Depends(get_current_user),
):
    logger.debug("generate_dungeon user_id=%s seed=%d floor=%d", user_id, body.seed, body.floor)
    layout = _generate_layout(body.seed, body.floor)
    logger.info(
        "Dungeon generated user_id=%s seed=%d floor=%d rooms=%d",
        user_id, body.seed, body.floor, layout["room_count"],
    )
    return DungeonResponse(**layout)
