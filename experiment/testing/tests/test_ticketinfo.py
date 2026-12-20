"""Ticketinfo service (forwards to Basic): 6 regression scenarios.

Expected prices are computed independently from the own fixture network (distances 0/120/300,
rates 0.35/1.25): (distance[end] - distance[start]) x rate, absolute tolerance 0.005.
"""
import math

from client import api
from contract import validate_response
from fixtures import TRAVEL_MS, Network, tag

S = "ticketinfo"
TI = "/api/v1/ticketinfoservice/ticketinfo"
SEED_ROUTE = "0b23bd3e-876a-4af3-b920-c50a90c90b04"
TOL = 0.005


def minimal_travel(net):
    """Business minimum for the own network: X -> Z."""
    return {"trip": {"trainTypeId": net.train_type, "routeId": net.route_id},
            "startingPlace": net.names[0], "endPlace": net.names[2]}


# --- POST /ticketinfo ---------------------------------------------------------------------------

# Request ticket information for an own trip from an intermediate station.
# Expect the own train type and both class prices calculated from the fixture
# distances and rates (tolerance 0.005).
def test_tki_01_a(mongo, request):
    net = Network(request, mongo, tag("TKI-01-A"))
    trip = net.trip_body(net.trip_id)
    travel = {"trip": {"tripId": {"type": net.trip_id[0], "number": net.trip_id[1:]},
                       "trainTypeId": trip["trainTypeId"], "routeId": trip["routeId"],
                       "startingStationId": trip["startingStationId"], "stationsId": trip["stationsId"],
                       "terminalStationId": trip["terminalStationId"], "startingTime": trip["startingTime"],
                       "endTime": trip["endTime"]},
              "startingPlace": net.names[1], "endPlace": net.names[2], "departureTime": TRAVEL_MS}

    response = api(S, "POST", TI, travel)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("trainType") or {}).get("id") == net.train_type
    # Y (120) -> Z (300): non-zero origin.
    prices = data.get("prices") or {}
    assert math.isclose(float(prices.get("economyClass")), (300 - 120) * Network.BASIC, abs_tol=TOL)
    assert math.isclose(float(prices.get("confortClass")), (300 - 120) * Network.FIRST, abs_tol=TOL)


# Request ticket information with only the properties used by the calculation.
# Expect both class prices of the whole own route (tolerance 0.005).
def test_tki_01_b(mongo, request):
    net = Network(request, mongo, tag("TKI-01-B"), trip=False)

    response = api(S, "POST", TI, minimal_travel(net))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # X (0) -> Z (300).
    prices = (response.json()["data"] or {}).get("prices") or {}
    assert math.isclose(float(prices.get("economyClass")), 300 * Network.BASIC, abs_tol=TOL)
    assert math.isclose(float(prices.get("confortClass")), 300 * Network.FIRST, abs_tol=TOL)


# Request ticket information with an unknown end station.
# Expect the business failure from Basic (status 0, result status false).
def test_tki_01_e(mongo, request):
    prefix = tag("TKI-01-E")
    net = Network(request, mongo, prefix, trip=False)
    travel = minimal_travel(net)
    travel["endPlace"] = prefix + "Unknown"

    response = api(S, "POST", TI, travel)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert (response.json()["data"] or {}).get("status") is False


# Request ticket information with an empty trip.trainTypeId.
# Expect a documented HTTP 400 naming trip.trainTypeId.
def test_tki_01_f():
    travel = {"trip": {"trainTypeId": "", "routeId": SEED_ROUTE},
              "startingPlace": "Shang Hai", "endPlace": "Nan Jing"}

    response = api(S, "POST", TI, travel)

    assert response.status_code == 400
    validate_response(S, response)
    assert "trip.trainTypeId" in [e.get("field") for e in response.json().get("errors") or []]


# --- GET /ticketinfo/{name} ---------------------------------------------------------------------

# Resolve the ID of the known seed station "Shang Hai" through Ticketinfo.
# Expect the ID "shanghai" forwarded from Basic and Station.
def test_tki_02_a():
    response = api(S, "GET", f"{TI}/Shang Hai")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == "shanghai"


# Resolve the ID of an unknown station name through Ticketinfo.
# Expect the forwarded status 0 with the name echoed as data.
def test_tki_02_c():
    name = tag("TKI-02-C") + "Unknown"

    response = api(S, "GET", f"{TI}/{name}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] == name
