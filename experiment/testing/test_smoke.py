from uuid import uuid4

from client import api
from contract import validate_response


def test_get_stations():
    response = api(
        "station", "GET", "/api/v1/stationservice/stations"
    )

    assert response.status_code == 200
    validate_response("station", response)
    assert response.json()["status"] == 1


def test_unknown_train():
    response = api(
        "train", "GET", f"/api/v1/trainservice/trains/{uuid4()}"
    )

    assert response.status_code == 200
    validate_response("train", response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


def test_create_station(mongo, request):
    station = {
        "id": str(uuid4()),
        "name": "Test station",
        "stayTime": 5,
    }

    db = mongo("station")

    # Register cleanup before creating the station.
    request.addfinalizer(
        lambda: db.station.delete_one({"_id": station["id"]})
    )

    response = api(
        "station", "POST",
        "/api/v1/stationservice/stations", station
    )

    assert response.status_code == 201
    validate_response("station", response)

    assert response.json()["status"] == 1

    stored = db.station.find_one({"_id": station["id"]})

    assert stored["name"] == station["name"]
    assert stored["stayTime"] == station["stayTime"]