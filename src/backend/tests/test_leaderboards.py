from datetime import date

import pytest

from src.players.models import Player
from tests.conftest import make_player_play


@pytest.fixture
def leaderboard_db(db):
    """Adds a tackle and a few more plays to the shared seed data."""
    db.add(
        Player(
            nfl_id=4,
            display_name="Delta Brown",
            draft_year=2023,
            nfl_position="T",
            birth_date=date(2000, 4, 4),
            college_name="Iowa",
            college_conference="Big Ten Conference",
        )
    )
    db.flush()
    db.add_all(
        [
            # Tackle: three pass-block snaps, one pressure and half a sack allowed.
            make_player_play(100, 1, 4, pressure_allowed=False, pass_rushers_encountered=1),
            make_player_play(
                100, 2, 4, pressure_allowed=True, sack_allowed=0.5, time_to_pressure_allowed=2.5
            ),
            make_player_play(200, 5, 4, pressure_allowed=False, pass_rushers_encountered=2),
            # Nullified plays are ignored.
            make_player_play(200, 6, 4, pressure_allowed=True, play_nullified_by_penalty=True),
            # WR: an incompletion on a route, and a rushing attempt.
            make_player_play(100, 2, 1, route_ran="GO", target=True, pass_result="I"),
            make_player_play(300, 1, 1, rush_yards=7),
            # DE: a pass rush ending in a sack, plus a coverage snap in man.
            make_player_play(
                100,
                2,
                2,
                pass_result="S",
                player_get_off=0.8,
                time_to_pressure=2.1,
                sack=1.0,
                tackle_for_loss=True,
            ),
            make_player_play(200, 5, 2, coverage_assignment="MAN"),
        ]
    )
    db.commit()
    return db


def rows_by_id(body) -> dict[int, dict]:
    return {row["nfl_id"]: row for row in body["rows"]}


def test_list_leaderboard_positions(client):
    body = client.get("/leaderboards").json()
    groups = {item["position"]: item["group"] for item in body}
    assert groups["WR"] == "receiving"
    assert groups["G"] == "pass_protection"
    assert groups["CB"] == "defense"
    assert "QB" not in groups and "K" not in groups
    # Roster order, like GET /positions.
    assert [item["position"] for item in body][:3] == ["RB", "FB", "WR"]


def test_pass_protection_leaderboard(client, leaderboard_db):
    body = client.get("/leaderboards/T").json()
    assert (body["group"], body["position"]) == ("pass_protection", "T")
    row = rows_by_id(body)[4]
    assert (row["games"], row["snaps"], row["pass_block_snaps"]) == (2, 3, 3)
    assert (row["pressures_allowed"], row["sacks_allowed"]) == (1, 0.5)
    assert row["pressure_rate_allowed"] == pytest.approx(1 / 3)
    assert row["avg_time_to_pressure"] == 2.5
    assert row["avg_rushers_encountered"] == 1.5


def test_receiving_leaderboard(client, leaderboard_db):
    body = client.get("/leaderboards/WR").json()
    assert body["group"] == "receiving"
    rows = rows_by_id(body)
    assert set(rows) == {1}  # Gamma (3) has no plays
    row = rows[1]
    assert (row["targets"], row["receptions"], row["receiving_yards"]) == (2, 1, 12)
    assert row["catch_rate"] == 0.5
    assert (row["routes"], row["yards_per_route"]) == (1, 12.0)
    assert (row["rushes"], row["rushing_yards"]) == (1, 7)
    assert row["yac_over_expected"] is None


def test_defense_leaderboard(client, leaderboard_db):
    row = rows_by_id(client.get("/leaderboards/DE").json())[2]
    assert (row["snaps"], row["pass_rush_snaps"], row["pressures"]) == (3, 1, 1)
    assert (row["pressure_rate"], row["sacks"]) == (1.0, 1.0)
    assert (row["tackles"], row["tackles_for_loss"]) == (1, 1)
    assert (row["coverage_snaps"], row["man_coverage_rate"]) == (1, 1.0)
    assert row["avg_get_off"] == 0.8
    assert "man_snaps" not in row


@pytest.mark.parametrize(
    ("params", "expected_snaps"),
    [
        ({"season": 2023}, 2),  # game 100
        ({"season": 2024}, 1),  # game 200 (the PRE game 300 has no tackle plays)
        ({"season_type": "REG"}, 3),
        ({"season": 2025}, None),
    ],
)
def test_leaderboard_season_filters(client, leaderboard_db, params, expected_snaps):
    rows = rows_by_id(client.get("/leaderboards/T", params=params).json())
    assert rows.get(4, {}).get("snaps") == expected_snaps


def test_leaderboard_position_without_metrics(client):
    assert client.get("/leaderboards/QB").status_code == 404
    assert client.get("/leaderboards/XX").status_code == 422
