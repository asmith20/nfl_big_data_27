import pytest


def ids(body) -> list[int]:
    return [item["nfl_id"] for item in body["items"]]


def test_health(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_list_players_default_page(client):
    body = client.get("/players").json()
    assert ids(body) == [1, 2, 3]
    assert (body["total"], body["limit"], body["offset"]) == (3, 100, 0)


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({"draft_year": 2024}, [2, 3]),
        ({"nfl_position": "WR"}, [1, 3]),
        ({"college_conference": "Big Ten Conference"}, [2]),
        ({"draft_year": 2024, "nfl_position": "WR"}, [3]),
        ({"name": "SMITH"}, [1, 3]),  # partial, case-insensitive
        ({"name": "nobody"}, []),
    ],
)
def test_list_players_filters(client, params, expected):
    body = client.get("/players", params=params).json()
    assert ids(body) == expected
    assert body["total"] == len(expected)


def test_list_players_pagination(client):
    body = client.get("/players", params={"limit": 1, "offset": 1}).json()
    assert ids(body) == [2]
    assert body["total"] == 3


def test_list_positions(client):
    body = client.get("/positions").json()
    assert body[:3] == ["QB", "RB", "FB"]
    assert {"WR", "DE", "LS"} <= set(body)
    assert len(body) == len(set(body))


def test_list_players_rejects_unknown_position(client):
    assert client.get("/players", params={"nfl_position": "XYZ"}).status_code == 422


@pytest.mark.parametrize("params", [{"limit": 0}, {"limit": 1001}, {"offset": -1}])
def test_list_players_rejects_invalid_paging(client, params):
    assert client.get("/players", params=params).status_code == 422


def test_get_player_includes_combine_and_career(client):
    body = client.get("/players/1").json()
    assert body["display_name"] == "Alpha Smith"
    assert body["birth_date"] == "2001-01-01"
    assert body["combine_result"]["forty"] == 4.38
    assert body["career_successes"]["pro_bowl_original_ballot"] == 1


def test_get_undrafted_player_without_career(client):
    body = client.get("/players/3").json()
    assert body["draft_round"] is None
    assert body["career_successes"] is None
    assert body["combine_result"]["nfl_id"] == 3


def test_get_player_not_found(client):
    response = client.get("/players/999")
    assert response.status_code == 404
    assert response.json() == {"detail": "Player not found"}


def test_list_career_successes(client):
    body = client.get("/career-successes").json()
    assert ids(body) == [1, 2]
    assert body["total"] == 2


def test_get_career_successes(client):
    body = client.get("/career-successes/2").json()
    assert body["career_defensive_snaps"] == 900


def test_get_career_successes_not_found(client):
    assert client.get("/career-successes/3").status_code == 404
