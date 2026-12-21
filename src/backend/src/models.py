"""Import every model so Base.metadata is complete (used by Alembic and relationship resolution)."""

from src.combine.models import CombineResult, CombineTracking
from src.database import Base
from src.game_tracking.models import GameTracking
from src.games.models import Game, PlayerPlay
from src.players.models import Player, PlayerCareerSuccesses

__all__ = [
    "Base",
    "CombineResult",
    "CombineTracking",
    "Game",
    "GameTracking",
    "Player",
    "PlayerCareerSuccesses",
    "PlayerPlay",
]
