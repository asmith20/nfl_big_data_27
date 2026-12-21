import pytest


def ids(body) -> list[int]:
    return [item["nfl_id"] for item in body["items"]]


@pytest.mark.parametrize(
    ("params", "expected"),
    [
        ({}, [1, 2, 3]),
        ({"draft_year": 2024}, [2, 3]),
        ({"combine_position": "WR"}, [1, 3]),
        ({"draft_year": 2024, "combine_position": "DL"}, [2]),
    ],
)
def test_list_combine_results_filters(client, params, expected):
    body = client.get("/combine-results", params=params).json()
    assert ids(body) == expected
    assert body["total"] == len(expected)


def test_get_combine_result_with_skipped_drill(client):
    body = client.get("/combine-results/2").json()
    assert body["combine_weight"] == 265
    assert body["forty"] is None


def test_get_combine_result_not_found(client):
    assert client.get("/combine-results/999").status_code == 404


def test_combine_tracking_filters_and_orders_by_time(client):
    body = client.get("/combine-tracking", params={"nfl_id": 1}).json()
    assert [item["s"] for item in body["items"]] == [0.0, 1.0, 2.0]
    assert {item["drill_type"] for item in body["items"]} == {"FORTY_YARD_DASH"}
    assert body["has_more"] is False
    assert "total" not in body


def test_combine_tracking_filter_by_drill_type(client):
    body = client.get("/combine-tracking", params={"drill_type": "THREE_CONE_DRILL"}).json()
    assert ids(body) == [2, 2]


def test_combine_tracking_has_more(client):
    body = client.get("/combine-tracking", params={"limit": 2}).json()
    assert len(body["items"]) == 2
    assert body["has_more"] is True


@pytest.mark.parametrize(("limit", "status"), [(10_000, 200), (10_001, 422)])
def test_combine_tracking_limit_cap(client, limit, status):
    assert client.get("/combine-tracking", params={"limit": limit}).status_code == status
