"""Travel service: 28 regression scenarios."""
import datetime as dt
import math

from client import api
from contract import validate_response
from fixtures import (PR, PROPORTION, RT, TR, TRAVEL_MS, TRIP_START_MS, Network, own_trip_cleanup,
                      service_today_noon, tag, trip_number)

S = "travel"
SEED_ROUTE = "0b23bd3e-876a-4af3-b920-c50a90c90b04"
ESSENTIALS = ("trainTypeId", "routeId", "startingStationId", "stationsId", "terminalStationId")
SEED_G9002 = {"trainTypeId": "ZhiDa", "routeId": SEED_ROUTE, "startingStationId": "shanghai",
              "stationsId": "nanjing", "terminalStationId": "taiyuan"}


# --- Test data helpers -----------------------------------------------------------------

def trip_doc(mongo, trip_id):
    return mongo("travel").trip.find_one({"_id.type": trip_id[0], "_id.number": trip_id[1:]})


def trip_key(trip):
    """"G12345678" from {"tripId": {"type": "G", "number": "12345678"}}."""
    tid = (trip or {}).get("tripId") or {}
    return f"{tid.get('type')}{tid.get('number')}"


def essentials(trip):
    return {k: (trip or {}).get(k) for k in ESSENTIALS}


def epoch_ms(d):
    return int(d.replace(tzinfo=dt.timezone.utc).timestamp() * 1000)


def search(net, **over):
    """Trip search X -> Z on 2030-01-15."""
    query = {"startingPlace": net.names[0], "endPlace": net.names[-1], "departureTime": TRAVEL_MS}
    query.update(over)
    return query


def detail(net, **over):
    query = {"tripId": net.trip_id, "travelDate": TRAVEL_MS, "from": net.names[0], "to": net.names[-1]}
    query.update(over)
    return query


# --- GET /trips --------------------------------------------------------------------------------

# List all trips.
# Verify that the seed trip G9002 is returned with its train type, route and stations.
def test_trv_01_a():
    response = api(S, "GET", TR + "/trips")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {trip_key(t): essentials(t) for t in response.json()["data"]}
    assert got.get("G9002") == SEED_G9002


# --- PUT /trips --------------------------------------------------------------------------------

# Update an own trip with a new intermediate station and new times.
# Verify that the changed fields are returned and stored, while train type, route
# and end stations are kept and no second record is created.
def test_trv_02_a(mongo, request):
    net = Network(request, mongo, tag("TRV-02-A"))
    old = net.trip_body(net.trip_id)
    new = {**old, "stationsId": net.ids[0], "startingTime": TRIP_START_MS + 3600000,
           "endTime": TRIP_START_MS + 7200000}
    changed = ("stationsId", "startingTime", "endTime")
    kept = ("trainTypeId", "routeId", "startingStationId", "terminalStationId")

    response = api(S, "PUT", TR + "/trips", new)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"] or {}
    assert {k: data.get(k) for k in changed} == {k: new[k] for k in changed}
    assert ({k: data.get(k) for k in kept}, trip_key(data)) == ({k: old[k] for k in kept}, net.trip_id)
    doc = trip_doc(mongo, net.trip_id)
    assert (doc["stationsId"], epoch_ms(doc["startingTime"]), epoch_ms(doc["endTime"])) == \
        (net.ids[0], new["startingTime"], new["endTime"])
    assert mongo("travel").trip.count_documents({"_id.number": net.trip_id[1:]}) == 1


# Update a trip whose ID does not exist.
# Characterization: the baseline answers status 1 with null data and creates nothing.
def test_trv_02_c(mongo, request):
    net = Network(request, mongo, tag("TRV-02-C"), trip=False)
    trip_id = trip_number()
    own_trip_cleanup(request, mongo, trip_id)

    response = api(S, "PUT", TR + "/trips", net.trip_body(trip_id))

    # Characterization: an unknown trip is answered with status 1 and null data.
    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] is None
    assert trip_doc(mongo, trip_id) is None


# Update a trip without the required tripId.
# Expect a documented HTTP 400 naming tripId and the own trip left unchanged.
def test_trv_02_d(mongo, request):
    net = Network(request, mongo, tag("TRV-02-D"))
    trip = {k: v for k, v in net.trip_body(net.trip_id).items() if k != "tripId"}

    response = api(S, "PUT", TR + "/trips", {**trip, "stationsId": net.ids[0]})

    assert response.status_code == 400
    validate_response(S, response)
    assert "tripId" in [e.get("field") for e in response.json().get("errors") or []]
    assert trip_doc(mongo, net.trip_id)["stationsId"] == net.ids[1]


# --- POST /trips -------------------------------------------------------------------------------

# Create an own trip with all properties.
# Expect HTTP 201 and a stored trip with the supplied values.
def test_trv_03_a(mongo, request):
    net = Network(request, mongo, tag("TRV-03-A"), trip=False)
    trip_id = trip_number()
    trip = net.add_trip(trip_id, create=False)   # registers the cleanup only

    response = api(S, "POST", TR + "/trips", trip)

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert essentials(trip_doc(mongo, trip_id)) == {k: trip[k] for k in ESSENTIALS}


# Create a trip with an ID that already exists.
# Characterization: status 1 is returned, but no duplicate is created and the trip is unchanged.
def test_trv_03_c(mongo, request):
    net = Network(request, mongo, tag("TRV-03-C"))

    response = api(S, "POST", TR + "/trips", {**net.trip_body(net.trip_id), "stationsId": net.ids[0]})

    # Characterization: a duplicate trip id is answered with status 1, without change.
    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert mongo("travel").trip.count_documents({"_id.number": net.trip_id[1:]}) == 1
    assert trip_doc(mongo, net.trip_id)["stationsId"] == net.ids[1]


# Create a trip without the required tripId.
# Expect a documented HTTP 400 naming tripId and no trip on the own route.
def test_trv_03_d(mongo, request):
    net = Network(request, mongo, tag("TRV-03-D"), trip=False)
    trip = {k: v for k, v in net.trip_body("G0").items() if k != "tripId"}

    response = api(S, "POST", TR + "/trips", trip)

    assert response.status_code == 400
    validate_response(S, response)
    assert "tripId" in [e.get("field") for e in response.json().get("errors") or []]
    assert mongo("travel").trip.count_documents({"routeId": net.route_id}) == 0


# --- GET /trips/{tripId} -----------------------------------------------------------------------

# Retrieve the known seed trip G9002 by its ID.
# Expect the seed train type, route and stations.
def test_trv_04_a():
    response = api(S, "GET", TR + "/trips/G9002")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert essentials(response.json()["data"]) == SEED_G9002


# Retrieve a trip whose ID does not exist.
# Expect status 0 with null data.
def test_trv_04_c():
    response = api(S, "GET", TR + f"/trips/{trip_number()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /trips/{tripId} --------------------------------------------------------------------

# Delete an own trip.
# Expect the deleted trip ID as data, the trip removed and the seed trip kept.
def test_trv_05_a(mongo, request):
    net = Network(request, mongo, tag("TRV-05-A"))

    response = api(S, "DELETE", TR + f"/trips/{net.trip_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == net.trip_id
    assert trip_doc(mongo, net.trip_id) is None
    assert trip_doc(mongo, "G9002") is not None


# Delete a trip whose ID does not exist.
# Expect status 0 and an unchanged trip count.
def test_trv_05_c(mongo):
    before = mongo("travel").trip.count_documents({})

    response = api(S, "DELETE", TR + f"/trips/{trip_number()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo("travel").trip.count_documents({}) == before


# --- POST /trips/routes ------------------------------------------------------------------------

# Query trips for two own routes with an unknown route ID between them.
# Expect one trip list per route ID in request order, empty for the unknown route.
def test_trv_06_a(mongo, request):
    prefix = tag("TRV-06-A")
    a = Network(request, mongo, prefix)
    b = Network(request, mongo, prefix + "n2")

    response = api(S, "POST", TR + "/trips/routes", [a.route_id, prefix + "unknown-route", b.route_id])

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # One sub-list per route id in request order; empty for the unknown route.
    assert [[trip_key(t) for t in sub] for sub in response.json()["data"]] == [[a.trip_id], [], [b.trip_id]]


# Query trips for an empty route ID list.
# Expect a controlled failure with null data.
def test_trv_06_d():
    response = api(S, "POST", TR + "/trips/routes", [])

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- POST /trips/left --------------------------------------------------------------------------

# Search trips for a known relation and future date.
# Expect exactly the own trip; a trip on the reverse route over the same stations
# is excluded by the travel-direction rule.
def test_trv_07_a(mongo, request):
    prefix = tag("TRV-07-A")
    net = Network(request, mongo, prefix)
    # A consistent trip on the reverse route Z -> Y -> X over the same stations must be excluded.
    reverse_route = "t4-" + prefix + "rev"
    reverse_trip = trip_number()
    request.addfinalizer(lambda: mongo("route").routes.delete_many({"_id": reverse_route}))
    request.addfinalizer(lambda: mongo("price").price_config.delete_many({"routeId": reverse_route}))
    own_trip_cleanup(request, mongo, reverse_trip)
    setup = api("route", "POST", RT, {"id": reverse_route, "startStation": net.ids[2], "endStation": net.ids[0],
                                      "stationList": ",".join(reversed(net.ids)), "distanceList": "0,180,300"})
    assert setup.json()["status"] == 1, setup.text
    setup = api("price", "POST", PR, {"routeId": reverse_route, "trainType": net.train_type,
                                      "basicPriceRate": Network.BASIC, "firstClassPriceRate": Network.FIRST})
    assert setup.json()["status"] == 1, setup.text
    setup = api("travel", "POST", TR + "/trips", {
        "tripId": reverse_trip, "trainTypeId": net.train_type, "routeId": reverse_route,
        "startingStationId": net.ids[2], "stationsId": net.ids[1], "terminalStationId": net.ids[0],
        "startingTime": TRIP_START_MS, "endTime": TRIP_START_MS + 300 * 60 * 1000})
    assert setup.json()["status"] == 1, setup.text

    response = api(S, "POST", TR + "/trips/left", search(net))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert sorted(trip_key(t) for t in data) == [net.trip_id]
    first = data[0] if data else {}
    assert (first.get("trainTypeId"), first.get("startingStation"), first.get("terminalStation")) == \
        (net.train_type, net.names[0], net.names[-1])


# Search trips without departureTime.
# Verify that the documented default "now" is applied: the search runs and returns
# the own trip, not the bare empty list of a missing date.
def test_trv_07_b(mongo, request):
    net = Network(request, mongo, tag("TRV-07-B"))
    query = search(net)
    # departureTime omitted: default "now" (an explicit null would yield the bare [] branch).
    query.pop("departureTime")

    response = api(S, "POST", TR + "/trips/left", query)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert sorted(trip_key(t) for t in data) == [net.trip_id]
    first = data[0] if data else {}
    assert (first.get("trainTypeId"), first.get("startingStation"), first.get("terminalStation")) == \
        (net.train_type, net.names[0], net.names[-1])


# Search trips for a station pair in reverse travel order.
# Expect status 1 with an empty list.
def test_trv_07_d(mongo, request):
    net = Network(request, mongo, tag("TRV-07-D"))

    # Reversed pair: no matching route.
    response = api(S, "POST", TR + "/trips/left", search(net, startingPlace=net.names[-1], endPlace=net.names[0]))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == []


# Search trips on a matching relation for yesterday (service time zone).
# Expect status 0 with null data because past dates are rejected.
def test_trv_07_e(mongo, request):
    net = Network(request, mongo, tag("TRV-07-E"))

    # Yesterday noon in the service time zone (Asia/Shanghai).
    response = api(S, "POST", TR + "/trips/left", search(net, departureTime=service_today_noon(-1)))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# Search trips with an empty startingPlace.
# Expect the documented alternative response: a bare empty JSON list without envelope.
def test_trv_07_f():
    response = api(S, "POST", TR + "/trips/left", {"startingPlace": "", "endPlace": "Nan Jing",
                                                   "departureTime": TRAVEL_MS})

    # Documented alternative response: a bare JSON list without the Response envelope.
    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() == []


# --- POST /trip_detail -------------------------------------------------------------------------

# Request trip details for an own trip and future date.
# Expect prices, times and left capacities derived from the fixture and the
# documented rules, and the own trip echoed.
def test_trv_08_a(mongo, request):
    net = Network(request, mongo, tag("TRV-08-A"))

    response = api(S, "POST", TR + "/trip_detail", detail(net))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    trip_response = data.get("tripResponse") or {}
    # Prices: distance 300 x rates 0.35 / 1.25 (absolute tolerance 0.005).
    assert math.isclose(float(trip_response.get("priceForEconomyClass")), 300 * Network.BASIC, abs_tol=0.005)
    assert math.isclose(float(trip_response.get("priceForConfortClass")), 300 * Network.FIRST, abs_tol=0.005)
    # Times: start 01:00Z, end + 300 min.
    assert (trip_response.get("startingTime"), trip_response.get("endTime")) == \
        (TRIP_START_MS, TRIP_START_MS + 300 * 60 * 1000)
    # Left tickets: floor(capacity x 0.5).
    assert (trip_response.get("economyClass"), trip_response.get("confortClass")) == \
        (int(Network.ECONOMY * PROPORTION), int(Network.CONFORT * PROPORTION))
    assert trip_key(data.get("trip")) == net.trip_id


# Request trip details for an own trip with yesterday as travel date.
# Expect status 1 with null tripResponse and null trip.
def test_trv_08_d(mongo, request):
    net = Network(request, mongo, tag("TRV-08-D"))

    response = api(S, "POST", TR + "/trip_detail", detail(net, travelDate=service_today_noon(-1)))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("tripResponse"), data.get("trip")) == (None, None)


# Request trip details for an unknown trip.
# Expect status 1 with null tripResponse and null trip.
def test_trv_08_e():
    response = api(S, "POST", TR + "/trip_detail", {"tripId": trip_number(), "travelDate": TRAVEL_MS,
                                                    "from": "Shang Hai", "to": "Nan Jing"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("tripResponse"), data.get("trip")) == (None, None)


# Request trip details without the required from property.
# Expect a documented HTTP 400 naming from.
def test_trv_08_f():
    # "from" omitted (required).
    response = api(S, "POST", TR + "/trip_detail", {"tripId": "G9002", "travelDate": TRAVEL_MS, "to": "Nan Jing"})

    assert response.status_code == 400
    validate_response(S, response)
    assert "from" in [e.get("field") for e in response.json().get("errors") or []]


# --- GET /train_types/{tripId} -----------------------------------------------------------------

# Retrieve the train type of the known seed trip G9002.
# Expect ZhiDa with average speed 120.
def test_trv_09_a():
    response = api(S, "GET", TR + "/train_types/G9002")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["id"], data["averageSpeed"]) == ("ZhiDa", 120)


# Retrieve the train type of an unknown trip.
# Expect status 0 with null data.
def test_trv_09_c():
    response = api(S, "GET", TR + f"/train_types/{trip_number()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- GET /routes/{tripId} ----------------------------------------------------------------------

# Retrieve the route of the known seed trip G9002.
# Expect the seed route ID and stations.
def test_trv_10_a():
    response = api(S, "GET", TR + "/routes/G9002")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["id"], data["stations"]) == (SEED_ROUTE, ["shanghai", "nanjing", "shijiazhuang", "taiyuan"])


# Retrieve the route of an unknown trip.
# Expect status 0 with null data.
def test_trv_10_c():
    response = api(S, "GET", TR + f"/routes/{trip_number()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# Retrieve the route for a one-character trip ID, below the documented minimum length.
# Expect status 0 with null data.
def test_trv_10_d():
    # One-character id is below the documented minLength 2.
    response = api(S, "GET", TR + "/routes/G")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- GET /admin_trip ---------------------------------------------------------------------------

# List all trips with their admin details.
# Verify that G9002 is returned with its seed route and train type.
def test_trv_11_a():
    response = api(S, "GET", TR + "/admin_trip")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {trip_key(a.get("trip")): ((a.get("route") or {}).get("id"), (a.get("trainType") or {}).get("id"))
           for a in response.json()["data"]}
    assert got.get("G9002") == (SEED_ROUTE, "ZhiDa")
