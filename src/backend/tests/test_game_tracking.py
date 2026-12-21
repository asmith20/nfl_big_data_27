def frames(body) -> list[tuple[int, str]]:
    return [(item["nfl_id"], item["time"]) for item in body["items"]]


def test_game_tracking_for_a_play_is_ordered_by_player_then_time(client):
    body = client.get("/game-tracking", params={"game_id": 100, "play_id": 1}).json()
    assert frames(body) == [
        (1, "2023-09-08T00:20:00"),
        (1, "2023-09-08T00:20:00.100000"),
        (1, "2023-09-08T00:20:00.200000"),
        (2, "2023-09-08T00:20:00"),
        (2, "2023-09-08T00:20:00.100000"),
    ]
    assert body["has_more"] is False


def test_game_tracking_filter_by_player(client):
    body = client.get("/game-tracking", params={"nfl_id": 2}).json()
    assert {item["nfl_id"] for item in body["items"]} == {2}
    assert len(body["items"]) == 2


def test_game_tracking_filter_by_event(client):
    body = client.get("/game-tracking", params={"event": "ball_snap"}).json()
    assert [item["nfl_id"] for item in body["items"]] == [1, 2]
    assert all(item["event"] == "ball_snap" for item in body["items"])


def test_game_tracking_frames_without_event_are_null(client):
    items = client.get("/game-tracking", params={"nfl_id": 1}).json()["items"]
    assert [item["event"] for item in items] == ["ball_snap", None, None]


def test_game_tracking_pagination(client):
    first = client.get("/game-tracking", params={"limit": 3}).json()
    rest = client.get("/game-tracking", params={"limit": 3, "offset": 3}).json()
    assert (len(first["items"]), first["has_more"]) == (3, True)
    assert (len(rest["items"]), rest["has_more"]) == (2, False)


def test_game_tracking_no_matches(client):
    body = client.get("/game-tracking", params={"game_id": 999}).json()
    assert body["items"] == []
    assert body["has_more"] is False
