import pytest


def game_ids(body) -> list[int]:
    return [item["game_id"] for item in body["items"]]


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, [100, 200, 300]),
        ({"season": 2024}, [200, 300]),
        ({"season_type": "PRE"}, [300]),
        ({"week": 1}, [100, 300]),
        ({"team": "KC"}, [100, 200]),  # home in 100, visitor in 200
        ({"season": 2024, "team": "KC"}, [200]),
    ],
)
def test_list_games_filters(client, params, expected):
    body = client.get("/games", params=params).json()
    assert game_ids(body) == expected
    assert body["total"] == len(expected)


def test_get_game(client):
    body = client.get("/games/200").json()
    assert (body["home_team_abbr"], body["visitor_team_abbr"]) == ("BUF", "KC")


def test_get_game_not_found(client):
    assert client.get("/games/999").status_code == 404


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, [(100, 1, 1), (100, 1, 2), (200, 5, 1)]),
        ({"game_id": 100}, [(100, 1, 1), (100, 1, 2)]),
        ({"nfl_id": 1}, [(100, 1, 1), (200, 5, 1)]),
        ({"team_abbr": "DET"}, [(100, 1, 2)]),
        ({"game_id": 100, "play_id": 1, "nfl_id": 2}, [(100, 1, 2)]),
    ],
)
def test_list_player_plays_filters(client, params, expected):
    body = client.get("/player-plays", params=params).json()
    keys = [(i["game_id"], i["play_id"], i["nfl_id"]) for i in body["items"]]
    assert keys == expected
    assert body["total"] == len(expected)


def test_player_play_fields(client):
    items = client.get("/player-plays", params={"nfl_id": 1}).json()["items"]
    catch, other = items
    assert (catch["target"], catch["rec_yards"], catch["pass_result"]) == (True, 12, "C")
    assert other["route_ran"] is None
    # Exposed under the corrected spelling, not the source CSV's typo.
    assert other["visitor_team_win_probability_added"] == 0.03
    assert "visitor_team_win_probility_added" not in other
