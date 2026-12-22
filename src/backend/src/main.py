from fastapi import FastAPI
from sqlalchemy import text

from src.combine.router import router as combine_router
from src.database import DbSession
from src.game_tracking.router import router as game_tracking_router
from src.games.router import router as games_router
from src.leaderboards.router import router as leaderboards_router
from src.players.router import router as players_router

# Importing every router also imports every domain's models, which SQLAlchemy needs
# to resolve relationships declared by class name (e.g. Player.combine_result).

app = FastAPI(title="NFL Big Data 2027 API")

app.include_router(players_router)
app.include_router(combine_router)
app.include_router(games_router)
app.include_router(game_tracking_router)
app.include_router(leaderboards_router)


@app.get("/health", tags=["meta"])
def health(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
