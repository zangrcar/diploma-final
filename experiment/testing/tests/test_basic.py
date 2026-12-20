"""Basic service: 6 regression scenarios.

Expected prices are computed independently: (distance[end] - distance[start]) x seed rate, with an
absolute tolerance of half a cent for the double arithmetic of the service.
"""
import math

from client import api
from contract import validate_response
from fixtures import TRAVEL_MS, tag

S = "basic"
BA = "/api/v1/basicservice/basic"
SEED_ROUTE = "0b23bd3e-876a-4af3-b920-c50a90c90b04"
# Seed route: shanghai 0 / nanjing 350 / shijiazhuang 1000 / taiyuan 1300; seed price ZhiDa 0.35 / 1.0.
TOL = 0.005


def minimal_travel():
    """Business minimum: trip.trainTypeId, trip.routeId, startingPlace, endPlace (Shang Hai -> Nan Jing)."""
    return {"trip": {"trainTypeId": "ZhiDa", "routeId": SEED_ROUTE},
            "startingPlace": "Shang Hai", "endPlace": "Nan Jing"}


# --- GET /basic/{stationName} -----------------------------------------------------------------

# Resolve the ID of the known seed station "Nan Jing" through Basic.
# Expect the ID "nanjing" provided by the Station service.
def test_bas_01_a():
    response = api(S, "GET", f"{BA}/Nan Jing")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == "nanjing"


# Resolve the ID of an unknown station name through Basic.
# Expect status 0 propagated from Station, with the name echoed as data.
def test_bas_01_c():
    name = tag("BAS-01-C") + "Unknown"

    response = api(S, "GET", f"{BA}/{name}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] == name


# --- POST /basic/travel ------------------------------------------------------------------------

# Calculate a seed travel from an intermediate station with all Travel properties.
# Expect train type ZhiDa and both class prices equal to the distance difference
# multiplied by the seed rates (tolerance 0.005).
def test_bas_02_a():
    travel = {"trip": {"tripId": {"type": "G", "number": "9002"}, "trainTypeId": "ZhiDa", "routeId": SEED_ROUTE,
                       "startingStationId": "shanghai", "stationsId": "nanjing", "terminalStationId": "taiyuan",
                       "startingTime": TRAVEL_MS + 9 * 3600 * 1000, "endTime": TRAVEL_MS + 20 * 3600 * 1000},
              "startingPlace": "Nan Jing", "endPlace": "Tai Yuan", "departureTime": TRAVEL_MS}

    response = api(S, "POST", BA + "/travel", travel)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert data.get("status") is True
    assert (data.get("trainType") or {}).get("id") == "ZhiDa"
    # Nan Jing (350) -> Tai Yuan (1300): non-zero origin.
    prices = data.get("prices") or {}
    assert math.isclose(float(prices.get("economyClass")), (1300 - 350) * 0.35, abs_tol=TOL)
    assert math.isclose(float(prices.get("confortClass")), (1300 - 350) * 1.0, abs_tol=TOL)


# Calculate a seed travel with only the properties used by the calculation.
# Expect both class prices equal to distance x seed rate (tolerance 0.005).
def test_bas_02_b():
    response = api(S, "POST", BA + "/travel", minimal_travel())

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # Shang Hai (0) -> Nan Jing (350).
    prices = (response.json()["data"] or {}).get("prices") or {}
    assert math.isclose(float(prices.get("economyClass")), 350 * 0.35, abs_tol=TOL)
    assert math.isclose(float(prices.get("confortClass")), 350 * 1.0, abs_tol=TOL)


# Calculate a travel with an unknown starting station.
# Expect a business failure (status 0) with result status false.
def test_bas_02_e():
    travel = minimal_travel()
    travel["startingPlace"] = tag("BAS-02-E") + "Unknown"

    response = api(S, "POST", BA + "/travel", travel)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert (response.json()["data"] or {}).get("status") is False


# Calculate a travel with an empty trip.trainTypeId, violating the minimum length.
# Expect a documented HTTP 400 naming trip.trainTypeId.
def test_bas_02_f():
    travel = minimal_travel()
    travel["trip"]["trainTypeId"] = ""

    response = api(S, "POST", BA + "/travel", travel)

    assert response.status_code == 400
    validate_response(S, response)
    assert "trip.trainTypeId" in [e.get("field") for e in response.json().get("errors") or []]
