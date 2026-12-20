"""Seat service: 4 regression scenarios.

Seat allocation is not a reservation (no record is written). The full-occupancy branch can loop forever and
is not executed; non-G/D trains call the excluded Travel2 service and are not used.
"""
import uuid

from client import api
from contract import validate_response
from fixtures import PROPORTION, TRAVEL_MS, Network, add_order, tag

S = "seat"
SE = "/api/v1/seatservice/seats"


def sell(request, mongo, prefix, net, account, seat, start, end, seat_class=3):
    """Sold ticket: an order of the own trip on 2030-01-15 (deleted after the test)."""
    add_order(request, mongo, "order", account, net.trip_id, seatNumber=str(seat), seatClass=seat_class,
              travelDate=TRAVEL_MS, contactsName=f"P{seat} {prefix}", **{"from": start, "to": end})


# --- POST /seats ---------------------------------------------------------------------------------

# Allocate a second-class seat on an own train with two seats already sold.
# Expect a seat within the economy capacity that is not already sold,
# and no reservation written.
def test_sea_01_a(mongo, request):
    prefix = tag("SEA-01-A")
    net = Network(request, mongo, prefix)   # economy capacity 11
    account = str(uuid.uuid4())
    for seat in (3, 4):
        sell(request, mongo, prefix, net, account, seat, net.ids[0], net.ids[2])
    orders_before = mongo("order").orders.count_documents({"trainNumber": net.trip_id})

    response = api(S, "POST", SE, {"travelDate": TRAVEL_MS, "trainNumber": net.trip_id,
                                   "startStation": net.ids[0], "destStation": net.ids[2], "seatType": 3})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    # Random seat within capacity and not sold (the exact number is not asserted).
    seat_no = data.get("seatNo")
    assert isinstance(seat_no, int) and 1 <= seat_no <= Network.ECONOMY, \
        f"seat {seat_no} outside 1..{Network.ECONOMY}"
    assert seat_no not in (3, 4), f"seat {seat_no} already sold"
    assert (data.get("startStation"), data.get("destStation")) == (net.ids[0], net.ids[2])
    # No reservation is written.
    assert mongo("order").orders.count_documents({"trainNumber": net.trip_id}) == orders_before


# Allocate a first-class seat after a sold ticket that ends before the requested start.
# Expect the released first-class seat 5 to be reused.
def test_sea_01_c(mongo, request):
    prefix = tag("SEA-01-C")
    net = Network(request, mongo, prefix, stations=4)   # x, y, z, w; confort capacity 7
    # Sold first-class seat 5 on x->y ends before the requested start z.
    sell(request, mongo, prefix, net, str(uuid.uuid4()), 5, net.ids[0], net.ids[1], seat_class=2)

    response = api(S, "POST", SE, {"travelDate": TRAVEL_MS, "trainNumber": net.trip_id,
                                   "startStation": net.ids[2], "destStation": net.ids[3], "seatType": 2})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert data.get("seatNo") == 5   # released seat reused
    assert (data.get("startStation"), data.get("destStation")) == (net.ids[2], net.ids[3])


# --- POST /seats/left_tickets --------------------------------------------------------------------

# Count left second-class tickets for the whole route with two seats sold.
# Expect floor(capacity x proportion) - sold = 3.
def test_sea_02_a(mongo, request):
    prefix = tag("SEA-02-A")
    net = Network(request, mongo, prefix)
    account = str(uuid.uuid4())
    for seat in (3, 4):
        sell(request, mongo, prefix, net, account, seat, net.ids[0], net.ids[2])

    response = api(S, "POST", SE + "/left_tickets", {"travelDate": TRAVEL_MS, "trainNumber": net.trip_id,
                                                     "startStation": net.ids[0], "destStation": net.ids[2],
                                                     "seatType": 3})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # Whole route: floor(capacity x p) - sold + reusable = floor(11 x 0.5) - 2 + 0.
    assert response.json()["data"] == int(Network.ECONOMY * PROPORTION) - 2 + 0


# Count left first-class tickets for a partial interval without sales.
# Expect floor(capacity x (1 - proportion)) = 3.
def test_sea_02_c(mongo, request):
    net = Network(request, mongo, tag("SEA-02-C"))

    response = api(S, "POST", SE + "/left_tickets", {"travelDate": TRAVEL_MS, "trainNumber": net.trip_id,
                                                     "startStation": net.ids[0], "destStation": net.ids[1],
                                                     "seatType": 2})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # Partial interval, no sales: floor(capacity x (1 - p)) = floor(7 x 0.5).
    assert response.json()["data"] == int(Network.CONFORT * (1 - PROPORTION))
