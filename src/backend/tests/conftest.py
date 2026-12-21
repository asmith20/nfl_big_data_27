"""Shared fixtures: an in-memory SQLite database seeded with a small, known dataset.

Tests never touch the real PostgreSQL database: the app's `get_db` dependency is
overridden to use the seeded session.
"""

import os

# Settings requires these; provide placeholders so tests run without a .env file.
# Real environment variables and src/.env still take precedence.
os.environ.setdefault("DATABASE_NAME", "test")
os.environ.setdefault("DATABASE_PASSWORD", "test")

from collections.abc import Iterator
from datetime import date, datetime

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from src.combine.models import CombineResult, CombineTracking
from src.database import Base, get_db
from src.game_tracking.models import GameTracking
from src.games.models import Game, PlayerPlay
from src.main import app
from src.players.models import Player, PlayerCareerSuccesses


@pytest.fixture
def db() -> Iterator[Session]:
    # StaticPool + check_same_thread=False: one shared in-memory connection that the
    # TestClient's worker threads can use.
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        seed(session)
        session.commit()
        yield session
    engine.dispose()


@pytest.fixture
def client(db: Session) -> Iterator[TestClient]:
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


# --- Seed data -------------------------------------------------------------------------


def make_player_play(game_id: int, play_id: int, nfl_id: int, **overrides) -> PlayerPlay:
    """A PlayerPlay with every required column filled in; override what a test cares about."""
    fields = dict(
        game_id=game_id,
        play_id=play_id,
        nfl_id=nfl_id,
        team_abbr="KC",
        play_description="(15:00) Test play.",
        quarter=1,
        down=1,
        yards_to_go=10,
        possession_team="KC",
        yardline_number=25,
        game_clock="15:00",
        pre_snap_home_score=0,
        pre_snap_visitor_score=0,
        expected_points_added=0.5,
        expected_points=1.2,
        play_nullified_by_penalty=False,
        pre_penalty_yards_gained=4,
        yards_gained=4,
        target=False,
    )
    fields.update(overrides)
    return PlayerPlay(**fields)


def seed(session: Session) -> None:
    session.add_all(
        [
            Player(
                nfl_id=1,
                display_name="Alpha Smith",
                draft_year=2023,
                nfl_position="WR",
                birth_date=date(2001, 1, 1),
                college_name="Alabama",
                college_conference="Southeastern Conference",
                draft_round=1,
                draft_pick_within_round=5,
                draft_overall_pick=5,
            ),
            Player(
                nfl_id=2,
                display_name="Beta Jones",
                draft_year=2024,
                nfl_position="DE",
                birth_date=date(2002, 2, 2),
                college_name="Ohio State",
                college_conference="Big Ten Conference",
                draft_round=2,
                draft_pick_within_round=10,
                draft_overall_pick=42,
            ),
            Player(  # undrafted, and has no career successes row
                nfl_id=3,
                display_name="Gamma Smithson",
                draft_year=2024,
                nfl_position="WR",
                birth_date=date(2002, 3, 3),
                college_name="Georgia",
                college_conference="Southeastern Conference",
            ),
        ]
    )
    session.flush()

    session.add_all(
        [
            PlayerCareerSuccesses(
                nfl_id=nfl_id,
                career_offensive_snaps=offense,
                career_defensive_snaps=defense,
                career_special_teams_snaps=50,
                career_games_active=30,
                career_games_started=20,
                ap_all_pro_1st_team=0,
                ap_all_pro_2nd_team=0,
                pro_bowl_original_ballot=pro_bowls,
            )
            for nfl_id, offense, defense, pro_bowls in [(1, 1500, 0, 1), (2, 0, 900, 0)]
        ]
    )
    session.add_all(
        [
            CombineResult(
                nfl_id=nfl_id,
                draft_year=year,
                combine_position=position,
                combine_height=73.5,
                combine_weight=weight,
                hand_size=9.5,
                arm_length=32.0,
                wing_span=77.0,
                forty=forty,
                ngs_athleticism_score=80,
            )
            for nfl_id, year, position, weight, forty in [
                (1, 2023, "WR", 195, 4.38),
                (2, 2024, "DL", 265, None),  # skipped the forty
                (3, 2024, "WR", 185, 4.52),
            ]
        ]
    )
    session.add_all(
        [
            CombineTracking(
                nfl_id=nfl_id,
                event_id=event_id,
                entity_type="PLAYER",
                time=datetime(2023, 3, 2, 18, 0, 0, tenth * 100_000),
                draft_year=2023,
                drill_type=drill_type,
                drill_name=drill_type,
                attempt=1,
                x=10.0 + tenth,
                y=20.0,
                s=float(tenth),
                a=1.0,
                dis=0.1,
                dir=90.0,
            )
            for nfl_id, event_id, drill_type, tenths in [
                (1, "forty-1", "FORTY_YARD_DASH", [0, 1, 2]),
                (2, "cone-2", "THREE_CONE_DRILL", [0, 1]),
            ]
            for tenth in tenths
        ]
    )
    session.add_all(
        [
            Game(
                game_id=100,
                game_key=1,
                season=2023,
                season_type="REG",
                week=1,
                home_team_abbr="KC",
                visitor_team_abbr="DET",
            ),
            Game(
                game_id=200,
                game_key=2,
                season=2024,
                season_type="REG",
                week=2,
                home_team_abbr="BUF",
                visitor_team_abbr="KC",
            ),
            Game(
                game_id=300,
                game_key=3,
                season=2024,
                season_type="PRE",
                week=1,
                home_team_abbr="NE",
                visitor_team_abbr="NYJ",
            ),
        ]
    )
    session.flush()

    session.add_all(
        [
            make_player_play(100, 1, 1, target=True, rec_yards=12, pass_result="C"),
            make_player_play(100, 1, 2, team_abbr="DET", tackle=1),
            make_player_play(200, 5, 1, visitor_team_win_probability_added=0.03),
        ]
    )
    session.add_all(
        [
            GameTracking(
                game_id=100,
                play_id=1,
                nfl_id=nfl_id,
                time=datetime(2023, 9, 8, 0, 20, 0, tenth * 100_000),
                x=30.0 + tenth,
                y=26.65,
                s=1.0,
                a=0.5,
                dis=0.1,
                o=90.0,
                dir=90.0,
                event="ball_snap" if tenth == 0 else None,
            )
            for nfl_id, tenths in [(1, [0, 1, 2]), (2, [0, 1])]
            for tenth in tenths
        ]
    )
