"""Route service: 12 regression scenarios."""
import uuid

from client import api
from contract import validate_response
from fixtures import RT, tag

S = "route"
SEED_ROUTE = "0b23bd3e-876a-4af3-b920-c50a90c90b04"
SEED_STATIONS = ["shanghai", "nanjing", "shijiazhuang", "taiyuan"]
SEED_DISTANCES = [0, 350, 1000, 1300]


# --- Test data helpers -----------------------------------------------------------------

def route_id(request, mongo):
    """New route id (>= 10 characters, so the service keeps it); the route is deleted after the test."""
    rid = "t4-" + str(uuid.uuid4())
    request.addfinalizer(lambda: mongo("route").routes.delete_many({"_id": rid}))
    return rid


def own_route(request, mongo, stations, distances):
    route = {"id": route_id(request, mongo), "startStation": stations[0], "endStation": stations[-1],
             "stationList": ",".join(stations), "distanceList": ",".join(str(d) for d in distances)}
    setup = api(S, "POST", RT, route)
    assert setup.json()["status"] == 1, setup.text
    return route


def stored(mongo, rid):
    """(stations, distances, startStationId, terminalStationId) of the stored route, or None."""
    d = mongo("route").routes.find_one({"_id": rid})
    if d is None:
        return None
    return d.get("stations"), d.get("distances"), d.get("startStationId"), d.get("terminalStationId")


# --- GET /routes -----------------------------------------------------------------------------

# List all routes.
# Verify that the seed route is returned with its stations and distances.
def test_rte_01_a():
    response = api(S, "GET", RT)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {x["id"]: (x.get("stations"), x.get("distances")) for x in response.json()["data"]}
    assert got.get(SEED_ROUTE) == (SEED_STATIONS, SEED_DISTANCES)


# --- POST /routes (create or modify) -----------------------------------------------------------

# Create a route with a new explicit ID and comma-separated station and distance lists.
# Verify that the ID is kept and the parsed lists and end stations are stored.
def test_rte_02_a(mongo, request):
    rid = route_id(request, mongo)

    response = api(S, "POST", RT, {"id": rid, "startStation": "shanghai", "endStation": "taiyuan",
                                   "stationList": "shanghai,nanjing,taiyuan", "distanceList": "0,300,1200"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"]["id"] == rid
    assert stored(mongo, rid) == (["shanghai", "nanjing", "taiyuan"], [0, 300, 1200], "shanghai", "taiyuan")


# Create a route without an ID.
# Verify that a UUID is generated and the parsed stations and distances are stored.
def test_rte_02_b(mongo, request):
    prefix = tag("RTE-02-B")
    stations = [prefix + "a", prefix + "b"]
    # The id is generated: delete routes with the fixture-only station list.
    request.addfinalizer(lambda: mongo("route").routes.delete_many({"stations": stations}))

    response = api(S, "POST", RT, {"startStation": stations[0], "endStation": stations[1],
                                   "stationList": ",".join(stations), "distanceList": "0,120"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    rid = response.json()["data"].get("id")
    assert isinstance(rid, str) and len(rid) == 36, f"expected generated UUID, got {rid!r}"
    assert stored(mongo, rid) == (stations, [0, 120], stations[0], stations[1])


# Submit a route with the ID of an existing own route and new distances.
# Expect the existing record to be modified, without creating a duplicate.
def test_rte_02_c(mongo, request):
    route = own_route(request, mongo, ["shanghai", "nanjing", "taiyuan"], [0, 300, 1200])

    # Existing id: the distances are modified.
    response = api(S, "POST", RT, {**route, "distanceList": "0,320,1250"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"] or {}
    assert (data.get("id"), data.get("stations"), data.get("distances")) == \
        (route["id"], ["shanghai", "nanjing", "taiyuan"], [0, 320, 1250])
    assert stored(mongo, route["id"])[1] == [0, 320, 1250]
    assert mongo("route").routes.count_documents({"_id": route["id"]}) == 1


# Create a route without the required stationList.
# Expect a documented HTTP 400 naming stationList and no route stored.
def test_rte_02_e(mongo, request):
    rid = route_id(request, mongo)

    # stationList omitted (required).
    response = api(S, "POST", RT, {"id": rid, "startStation": "shanghai", "endStation": "taiyuan",
                                   "distanceList": "0,1300"})

    assert response.status_code == 400
    validate_response(S, response)
    assert "stationList" in [e.get("field") for e in response.json().get("errors") or []]
    assert mongo("route").routes.count_documents({"_id": rid}) == 0


# Create a route whose station and distance lists have different lengths.
# Expect a business failure (status 0, not HTTP 400) and no route stored.
def test_rte_02_f(mongo, request):
    rid = route_id(request, mongo)

    # Three stations, two distances.
    response = api(S, "POST", RT, {"id": rid, "startStation": "shanghai", "endStation": "taiyuan",
                                   "stationList": "shanghai,nanjing,taiyuan", "distanceList": "0,300"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
    assert mongo("route").routes.count_documents({"_id": rid}) == 0


# --- GET /routes/{startId}/{terminalId} ---------------------------------------------------------

# Search routes between a start and a terminal station.
# Expect only the own route containing both stations in travel order;
# the reversed route over the same stations is excluded.
def test_rte_03_a(mongo, request):
    prefix = tag("RTE-03-A")
    x, y, z = prefix + "x", prefix + "y", prefix + "z"
    forward = own_route(request, mongo, [x, y, z], [0, 10, 30])
    reversed_route = own_route(request, mongo, [z, y, x], [0, 20, 30])

    response = api(S, "GET", f"{RT}/{x}/{z}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    ids = [o["id"] for o in response.json()["data"]]
    assert sorted(ids) == [forward["id"]]
    assert reversed_route["id"] not in ids, "reversed route returned"


# Search routes for a station pair given in reverse travel order.
# Expect a controlled failure because no route matches.
def test_rte_03_d(mongo, request):
    prefix = tag("RTE-03-D")
    x, y, z = prefix + "x", prefix + "y", prefix + "z"
    own_route(request, mongo, [x, y, z], [0, 10, 30])

    response = api(S, "GET", f"{RT}/{z}/{x}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- GET /routes/{routeId} ---------------------------------------------------------------------

# Retrieve the known seed route by its ID.
# Expect the seed stations and distances.
def test_rte_04_a():
    response = api(S, "GET", f"{RT}/{SEED_ROUTE}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["stations"], data["distances"]) == (SEED_STATIONS, SEED_DISTANCES)


# Retrieve a route whose ID does not exist.
# Expect status 0 with null data.
def test_rte_04_c():
    response = api(S, "GET", f"{RT}/{tag('RTE-04-C')}unknown")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /routes/{routeId} ------------------------------------------------------------------

# Delete an own route.
# Expect the deleted ID as data, the route removed and the seed route kept.
def test_rte_05_a(mongo, request):
    route = own_route(request, mongo, ["shanghai", "taiyuan"], [0, 1300])

    response = api(S, "DELETE", f"{RT}/{route['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == route["id"]
    assert mongo("route").routes.count_documents({"_id": route["id"]}) == 0
    assert mongo("route").routes.count_documents({"_id": SEED_ROUTE}) == 1


# Delete a route ID that is not present.
# Expect a reported success with the ID echoed and an unchanged route count.
def test_rte_05_c(mongo):
    rid = tag("RTE-05-C") + "absent-route"
    before = mongo("route").routes.count_documents({})

    # Deleting an absent id reports success.
    response = api(S, "DELETE", f"{RT}/{rid}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == rid
    assert mongo("route").routes.count_documents({}) == before
