"""Order-other service: 36 regression scenarios (ORO-03-B and ORO-15-B are included conditional scenarios).

The same scenarios exist for Order in test_order.py. Order statuses: 0 NOTPAID, 1 PAID,
2 COLLECTED, 3 CHANGE, 4 CANCEL. Seat classes: 2 FIRST, 3 SECOND.
"""
import datetime as dt
import random
import time
import uuid
from decimal import Decimal

from client import api
from contract import validate_response
from fixtures import O, TRAVEL_DAY, TRAVEL_MS, account_orders_cleanup, add_order, java_date, ms, order_body, tag

S = "order-other"
BASE = O[S]
FIELDS = ("accountId", "contactsName", "documentType", "contactsDocumentNumber", "trainNumber", "coachNumber",
          "seatClass", "seatNumber", "from", "to", "status", "price", "travelDate", "travelTime", "boughtDate")

CHECK = dt.datetime(2030, 1, 15, tzinfo=dt.timezone.utc)
BS = ms(dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc))    # travelDateStart = boughtDateStart
BE = ms(dt.datetime(2026, 2, 1, tzinfo=dt.timezone.utc))    # boughtDateEnd
TE = ms(dt.datetime(2030, 1, 20, tzinfo=dt.timezone.utc))   # travelDateEnd
MID = ms(dt.datetime(2026, 1, 15, tzinfo=dt.timezone.utc))


# --- Test data helpers -----------------------------------------------------------------

def train():
    return f"Z{random.randint(10_000_000, 99_999_999)}"


def new_account(request, mongo):
    """Fresh account id; all its orders are deleted after the test."""
    account = str(uuid.uuid4())
    account_orders_cleanup(request, mongo, S, account)
    return account


def own_order(request, mongo, prefix, **over):
    """Order of a fresh account created through POST /admin. Returns (created order, request body)."""
    return add_order(request, mongo, S, str(uuid.uuid4()), train(), contactsName=f"Passenger {prefix}", **over)


def stored_order(mongo, order_id):
    """Stored business fields with UUIDs as strings and dates as epoch milliseconds (None if absent)."""
    d = mongo(S).orders.find_one({"_id": uuid.UUID(order_id)})
    return None if d is None else normalize(d)


def normalize(d):
    out = {}
    for k in FIELDS:
        v = d.get(k)
        if isinstance(v, uuid.UUID):
            v = str(v)
        elif isinstance(v, dt.datetime):
            v = int(v.replace(tzinfo=dt.timezone.utc).timestamp() * 1000)
        out[k] = v
    return out


def sold_tickets_fixture(request, mongo, prefix):
    """Three sold tickets of one train on 2030-01-15 plus one order of another train.
    Returns (train number, expected sorted (seatNo, from, to) tuples)."""
    train_number = train()
    account = new_account(request, mongo)
    tickets = []
    for i, (start, end) in enumerate([("shanghai", "nanjing"), ("nanjing", "taiyuan"), ("shanghai", "taiyuan")]):
        add_order(request, mongo, S, account, train_number, seatNumber=str(i + 7), contactsName=f"P{i} {prefix}",
                  **{"from": start, "to": end})
        tickets.append((i + 7, start, end))
    add_order(request, mongo, S, account, train(), seatNumber="99", contactsName=f"Other {prefix}")
    return train_number, sorted(tickets)


def filter_fixture(request, mongo, prefix):
    """Account with one order matching all filters of query_body() and one witness per filter violating
    only that filter. Returns (account, {name: order id}).

    Known limitation: the source compares the travel-date lower bound with boughtDateStart, so
    travelDateStart = boughtDateStart is used and the stand-alone travelDateStart filter is not claimed.
    """
    account = new_account(request, mongo)
    specs = {"match": dict(status=1, boughtDate=MID),
             "wrong_status": dict(status=0, boughtDate=MID),
             "bought_boundary": dict(status=1, boughtDate=BE),             # == boughtDateEnd: excluded
             "travel_after_end": dict(status=1, boughtDate=MID, travelDate=TE + 86400000)}
    ids = {}
    for i, (name, over) in enumerate(specs.items()):
        created, _ = add_order(request, mongo, S, account, train(), seatNumber=str(i + 1),
                               contactsName=f"{name} {prefix}", **over)
        ids[name] = created["id"]
    return account, ids


def query_body(account, **over):
    query = {"loginId": account, "travelDateStart": BS, "travelDateEnd": TE, "boughtDateStart": BS,
             "boughtDateEnd": BE, "state": 1, "enableTravelDateQuery": True, "enableBoughtDateQuery": True,
             "enableStateQuery": True}
    query.update(over)
    return query


def fields(d, names):
    return {k: (d or {}).get(k) for k in names}


def sold_set(data):
    return sorted((t.get("seatNo"), t.get("startStation"), t.get("destStation"))
                  for t in (data or {}).get("soldTickets", []))


# --- GET /order ------------------------------------------------------------------------

# List all Order-other orders.
# Verify that an own order created in setup is returned with all its business fields.
def test_oro_01_a(mongo, request):
    created, order = own_order(request, mongo, tag("ORO-01-A"))

    response = api(S, "GET", BASE)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    mine = [fields(x, FIELDS) for x in response.json()["data"] if x.get("id") == created["id"]]
    assert mine == [fields(order, FIELDS)]


# --- PUT /order and PUT /order/admin -----------------------------------------------------

CHANGED = {"seatNumber": "42", "coachNumber": 9, "price": "250.0", "status": 1}


# Save changes of an own Order-other order (seat, coach, price, status, contact name).
# Verify that the changed values are returned and stored and the account is kept.
def test_oro_02_a(mongo, request):
    created, order = own_order(request, mongo, tag("ORO-02-A"))
    new = {**order, "id": created["id"], **CHANGED, "contactsName": order["contactsName"] + " v2"}

    response = api(S, "PUT", BASE, new)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], ("id", *CHANGED, "contactsName", "accountId")) == \
        {"id": created["id"], **CHANGED, "contactsName": new["contactsName"], "accountId": order["accountId"]}
    doc = stored_order(mongo, created["id"])
    assert fields(doc, (*CHANGED, "contactsName")) == {**CHANGED, "contactsName": new["contactsName"]}
    assert doc["accountId"] == order["accountId"]


# Save changes of an Order-other order whose UUID does not exist.
# Expect status 0 with null data and nothing stored.
def test_oro_02_c(mongo, request):
    account = new_account(request, mongo)
    unknown = str(uuid.uuid4())

    response = api(S, "PUT", BASE, {**order_body(account, train()), "id": unknown})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
    assert mongo(S).orders.count_documents(
        {"$or": [{"_id": uuid.UUID(unknown)}, {"accountId": uuid.UUID(account)}]}) == 0


# Update an own Order-other order through the admin operation.
# Verify that the changed values are returned and stored and the account is kept.
def test_oro_14_a(mongo, request):
    created, order = own_order(request, mongo, tag("ORO-14-A"))
    new = {**order, "id": created["id"], **CHANGED, "contactsName": order["contactsName"] + " v2"}

    response = api(S, "PUT", BASE + "/admin", new)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], ("id", *CHANGED, "contactsName", "accountId")) == \
        {"id": created["id"], **CHANGED, "contactsName": new["contactsName"], "accountId": order["accountId"]}
    doc = stored_order(mongo, created["id"])
    assert fields(doc, (*CHANGED, "contactsName")) == {**CHANGED, "contactsName": new["contactsName"]}
    assert doc["accountId"] == order["accountId"]


# Update an Order-other order whose UUID does not exist through the admin operation.
# Expect status 0 with null data and nothing stored.
def test_oro_14_c(mongo, request):
    account = new_account(request, mongo)
    unknown = str(uuid.uuid4())

    response = api(S, "PUT", BASE + "/admin", {**order_body(account, train()), "id": unknown})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
    assert mongo(S).orders.count_documents(
        {"$or": [{"_id": uuid.UUID(unknown)}, {"accountId": uuid.UUID(account)}]}) == 0


# --- POST /order and POST /order/admin ----------------------------------------------------

# Create a full valid Order-other order with a client-supplied ID.
# Expect one stored order with the supplied values and a generated ID
# (the request ID is ignored).
def test_oro_03_a(mongo, request):
    account = new_account(request, mongo)
    sent = str(uuid.uuid4())
    order = {"id": sent, **order_body(account, train(), contactsName=f"Passenger {tag('ORO-03-A')}")}

    response = api(S, "POST", BASE, order)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    docs = list(mongo(S).orders.find({"accountId": uuid.UUID(account)}))
    assert [normalize(d) for d in docs] == [fields(order, FIELDS)]
    assert fields(data, FIELDS) == fields(order, FIELDS)
    # The request id is ignored; the returned id is the generated, stored id.
    assert data.get("id") != sent
    assert docs and data.get("id") == str(docs[0]["_id"])


# Create a minimal valid Order-other order without ID and boughtDate.
# Verify that boughtDate defaults to the current time and an ID is generated.
def test_oro_03_b(mongo, request):
    account = new_account(request, mongo)
    order = order_body(account, train(), contactsName=f"Passenger {tag('ORO-03-B')}")
    order.pop("boughtDate")
    t0 = int(time.time() * 1000)

    response = api(S, "POST", BASE, order)

    t1 = int(time.time() * 1000)
    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    docs = [normalize(d) for d in mongo(S).orders.find({"accountId": uuid.UUID(account)})]
    assert fields(data, order) == order
    assert [fields(d, order) for d in docs] == [order]
    # The omitted boughtDate defaults to the current time.
    bought = docs[0]["boughtDate"] if docs else None
    assert bought is not None and t0 - 2000 <= bought <= t1 + 2000, f"boughtDate {bought} not in [{t0}, {t1}]"
    assert isinstance(data.get("id"), str) and len(data["id"]) == 36


# Create an Order-other order with the same business data as an existing order.
# Expect a rejection by business equality (status 0) and no duplicate order.
def test_oro_03_c(mongo, request):
    _, order = own_order(request, mongo, tag("ORO-03-C"))

    # Same business data with a fresh client id: duplication is detected by business equality.
    response = api(S, "POST", BASE, {"id": str(uuid.uuid4()), **order})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo(S).orders.count_documents({"accountId": uuid.UUID(order["accountId"])}) == 1


# Create a full valid Order-other order through the admin operation with a client-supplied ID.
# Expect one stored order with the supplied values and a generated ID.
def test_oro_15_a(mongo, request):
    account = new_account(request, mongo)
    sent = str(uuid.uuid4())
    order = {"id": sent, **order_body(account, train(), contactsName=f"Passenger {tag('ORO-15-A')}")}

    response = api(S, "POST", BASE + "/admin", order)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    docs = list(mongo(S).orders.find({"accountId": uuid.UUID(account)}))
    assert [normalize(d) for d in docs] == [fields(order, FIELDS)]
    assert fields(data, FIELDS) == fields(order, FIELDS)
    assert data.get("id") != sent
    assert docs and data.get("id") == str(docs[0]["_id"])


# Create a minimal valid Order-other order through the admin operation without ID and boughtDate.
# Verify that boughtDate defaults to the current time and an ID is generated.
def test_oro_15_b(mongo, request):
    account = new_account(request, mongo)
    order = order_body(account, train(), contactsName=f"Passenger {tag('ORO-15-B')}")
    order.pop("boughtDate")
    t0 = int(time.time() * 1000)

    response = api(S, "POST", BASE + "/admin", order)

    t1 = int(time.time() * 1000)
    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    docs = [normalize(d) for d in mongo(S).orders.find({"accountId": uuid.UUID(account)})]
    assert fields(data, order) == order
    assert [fields(d, order) for d in docs] == [order]
    bought = docs[0]["boughtDate"] if docs else None
    assert bought is not None and t0 - 2000 <= bought <= t1 + 2000, f"boughtDate {bought} not in [{t0}, {t1}]"
    assert isinstance(data.get("id"), str) and len(data["id"]) == 36


# Create an Order-other order with duplicate business data through the admin operation.
# Expect a rejection (status 0) and no duplicate order.
def test_oro_15_c(mongo, request):
    _, order = own_order(request, mongo, tag("ORO-15-C"))

    response = api(S, "POST", BASE + "/admin", {"id": str(uuid.uuid4()), **order})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo(S).orders.count_documents({"accountId": uuid.UUID(order["accountId"])}) == 1


# --- GET /order/{travelDate}/{trainNumber} (sold seat counters) -------------------------------

# Count sold seats of an Order-other train on a travel date, with orders in different
# seat classes and one cancelled order.
# Expect per-class counters (first 2, second 1) with the cancelled order excluded.
def test_oro_04_a(mongo, request):
    prefix = tag("ORO-04-A")
    train_number = train()
    account = new_account(request, mongo)
    # First class status 0 and 1, second class status 2, cancelled first class (status 4, not counted).
    for i, (seat_class, status) in enumerate([(2, 0), (2, 1), (3, 2), (2, 4)]):
        add_order(request, mongo, S, account, train_number, seatClass=seat_class, status=status,
                  seatNumber=str(i + 1), contactsName=f"P{i} {prefix}")

    response = api(S, "GET", f"{BASE}/{java_date(TRAVEL_DAY)}/{train_number}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert fields(data, ("noSeat", "businessSeat", "firstClassSeat", "secondClassSeat", "hardSeat", "softSeat",
                         "hardBed", "softBed", "highSoftBed")) == \
        {"noSeat": 0, "businessSeat": 0, "firstClassSeat": 2, "secondClassSeat": 1, "hardSeat": 0,
         "softSeat": 0, "hardBed": 0, "softBed": 0, "highSoftBed": 0}
    assert (data.get("trainNumber"), data.get("travelDate")) == (train_number, TRAVEL_MS)


# Count sold seats of an Order-other train without orders on the travel date.
# Expect status 1 with all counters 0.
def test_oro_04_d():
    response = api(S, "GET", f"{BASE}/{java_date(TRAVEL_DAY)}/{train()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("firstClassSeat"), data.get("secondClassSeat"), data.get("noSeat")) == (0, 0, 0)


# --- GET /order/{orderId} -------------------------------------------------------------------

# Retrieve an own Order-other order by its UUID.
# Expect all business fields equal to the fixture order.
def test_oro_05_a(mongo, request):
    created, order = own_order(request, mongo, tag("ORO-05-A"), seatNumber="33", price="77.7")

    response = api(S, "GET", f"{BASE}/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], FIELDS) == fields(order, FIELDS)


# Retrieve an Order-other order whose UUID does not exist.
# Expect status 0 with null data.
def test_oro_05_c():
    response = api(S, "GET", f"{BASE}/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /order/{orderId} ----------------------------------------------------------------

# Delete one of two own Order-other orders.
# Expect the deleted order ID, the order removed and the other order kept.
def test_oro_06_a(mongo, request):
    prefix = tag("ORO-06-A")
    created, _ = own_order(request, mongo, prefix)
    other, _ = own_order(request, mongo, prefix)

    response = api(S, "DELETE", f"{BASE}/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    # Order returns the deleted order, Order-other only its UUID.
    deleted = data.get("id") if isinstance(data, dict) else data
    assert deleted == created["id"]
    assert stored_order(mongo, created["id"]) is None
    assert stored_order(mongo, other["id"]) is not None


# Delete an Order-other order whose UUID does not exist.
# Expect status 0 and an unchanged order count.
def test_oro_06_c(mongo):
    before = mongo(S).orders.count_documents({})

    response = api(S, "DELETE", f"{BASE}/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo(S).orders.count_documents({}) == before


# --- POST /order/tickets ----------------------------------------------------------------------

# Query the sold tickets of an Order-other train and date.
# Expect exactly the three (seat, from, to) tickets of that train;
# an order of another train is excluded.
def test_oro_07_a(mongo, request):
    train_number, tickets = sold_tickets_fixture(request, mongo, tag("ORO-07-A"))

    response = api(S, "POST", BASE + "/tickets", {"travelDate": TRAVEL_MS, "trainNumber": train_number,
                                                  "startStation": "shanghai", "destStation": "nanjing",
                                                  "seatType": 2})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sold_set(response.json()["data"]) == tickets


# Query the sold tickets of an Order-other train and date with only travelDate and trainNumber.
# Expect the same three tickets, because the other properties are not used.
def test_oro_07_b(mongo, request):
    train_number, tickets = sold_tickets_fixture(request, mongo, tag("ORO-07-B"))

    # Only travelDate and trainNumber are used by the query.
    response = api(S, "POST", BASE + "/tickets", {"travelDate": TRAVEL_MS, "trainNumber": train_number})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sold_set(response.json()["data"]) == tickets


# Query the sold tickets of an Order-other train without orders.
# Expect status 0 with null data.
def test_oro_07_d():
    response = api(S, "POST", BASE + "/tickets", {"travelDate": TRAVEL_MS, "trainNumber": train(),
                                                  "startStation": "shanghai", "destStation": "nanjing",
                                                  "seatType": 2})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- GET /order/status/{orderId}/{status} ----------------------------------------------------

# Change the status of an own unpaid Order-other order to PAID (0 -> 1).
# Verify the new status through a readback of the order.
def test_oro_08_a(mongo, request):
    created, _ = own_order(request, mongo, tag("ORO-08-A"), status=0)

    response = api(S, "GET", f"{BASE}/status/{created['id']}/1")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    readback = api(S, "GET", f"{BASE}/{created['id']}")
    assert readback.status_code == 200
    validate_response(S, readback)
    assert readback.json()["status"] == 1
    assert (readback.json()["data"] or {}).get("status") == 1
    assert response.json()["data"].get("id") == created["id"]


# Change the status of an Order-other order whose UUID does not exist.
# Expect status 0 with null data.
def test_oro_08_e():
    response = api(S, "GET", f"{BASE}/status/{uuid.uuid4()}/1")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- GET /order/security/{checkDate}/{accountId} ----------------------------------------------

# Calculate the Order-other security counters for an account with orders of different
# statuses and one order exactly one hour old (excluded boundary).
# Expect 2 orders in the last hour and 2 valid orders.
def test_oro_09_a(mongo, request):
    prefix = tag("ORO-09-A")
    account = new_account(request, mongo)
    specs = [(30, 0), (60, 1), (180, 4), (15, 4)]   # (minutes before checkDate, status)
    for i, (minutes, status) in enumerate(specs):
        add_order(request, mongo, S, account, train(), status=status, seatNumber=str(i + 1),
                  contactsName=f"P{i} {prefix}", boughtDate=ms(CHECK - dt.timedelta(minutes=minutes)))

    response = api(S, "GET", f"{BASE}/security/{java_date(CHECK)}/{account}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    # Last hour: strictly after checkDate - 1h -> 30 and 15 min (60 min is the excluded boundary).
    # Valid orders: status 0/1/2 -> 30 and 60 min.
    assert (data.get("orderNumInLastOneHour"), data.get("orderNumOfValidOrder")) == (2, 2)


# Calculate the Order-other security counters for an account without orders.
# Expect both counters 0.
def test_oro_09_e():
    response = api(S, "GET", f"{BASE}/security/{java_date(CHECK)}/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("orderNumInLastOneHour"), data.get("orderNumOfValidOrder")) == (0, 0)


# --- POST /order/refresh ----------------------------------------------------------------------

# Refresh-query Order-other orders with all filters enabled, against one matching order
# and one witness violating each filter.
# Expect only the matching order, with station IDs converted to names.
def test_oro_10_a(mongo, request):
    account, ids = filter_fixture(request, mongo, tag("ORO-10-A"))

    response = api(S, "POST", BASE + "/refresh", query_body(account))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert sorted(x["id"] for x in data) == [ids["match"]]
    # Station ids are converted to names.
    assert [(x.get("from"), x.get("to")) for x in data] == [("Shang Hai", "Nan Jing")]


# Refresh-query Order-other orders with only loginId.
# Expect all four own orders, with station IDs converted to names.
def test_oro_10_b(mongo, request):
    account, ids = filter_fixture(request, mongo, tag("ORO-10-B"))

    response = api(S, "POST", BASE + "/refresh", {"loginId": account})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert sorted(x["id"] for x in data) == sorted(ids.values())
    assert sorted({(x.get("from"), x.get("to")) for x in data}) == [("Shang Hai", "Nan Jing")]


# Refresh-query Order-other orders with filters that match no order (state 6).
# Expect status 1 with an empty list.
def test_oro_10_d(mongo, request):
    account, _ = filter_fixture(request, mongo, tag("ORO-10-D"))

    response = api(S, "POST", BASE + "/refresh", query_body(account, state=6))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == []


# Refresh-query Order-other orders without the required loginId.
# Expect a documented HTTP 400 naming loginId.
def test_oro_10_f(mongo, request):
    account, _ = filter_fixture(request, mongo, tag("ORO-10-F"))
    query = query_body(account)
    query.pop("loginId")

    response = api(S, "POST", BASE + "/refresh", query)

    assert response.status_code == 400
    validate_response(S, response)
    assert "loginId" in [e.get("field") for e in response.json().get("errors") or []]


# --- POST /order/query ------------------------------------------------------------------------

# Query Order-other orders with all filters enabled, against one matching order
# and one witness violating each filter.
# Expect only the matching order.
def test_oro_11_a(mongo, request):
    account, ids = filter_fixture(request, mongo, tag("ORO-11-A"))

    response = api(S, "POST", BASE + "/query", query_body(account))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sorted(x["id"] for x in response.json()["data"]) == [ids["match"]]


# Query Order-other orders with only loginId.
# Expect all four own orders of the account.
def test_oro_11_b(mongo, request):
    account, ids = filter_fixture(request, mongo, tag("ORO-11-B"))

    response = api(S, "POST", BASE + "/query", {"loginId": account})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sorted(x["id"] for x in response.json()["data"]) == sorted(ids.values())


# Query Order-other orders with filters that match no order (state 6).
# Expect status 1 with an empty list.
def test_oro_11_d(mongo, request):
    account, _ = filter_fixture(request, mongo, tag("ORO-11-D"))

    response = api(S, "POST", BASE + "/query", query_body(account, state=6))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == []


# Query Order-other orders without the required loginId.
# Expect a documented HTTP 400 naming loginId.
def test_oro_11_f(mongo, request):
    account, _ = filter_fixture(request, mongo, tag("ORO-11-F"))
    query = query_body(account)
    query.pop("loginId")

    response = api(S, "POST", BASE + "/query", query)

    assert response.status_code == 400
    validate_response(S, response)
    assert "loginId" in [e.get("field") for e in response.json().get("errors") or []]


# --- GET /order/price/{orderId} -----------------------------------------------------------------

# Retrieve the price of an own Order-other order.
# Expect the fixture price 123.45 (compared numerically).
def test_oro_12_a(mongo, request):
    created, _ = own_order(request, mongo, tag("ORO-12-A"), price="123.45")

    response = api(S, "GET", f"{BASE}/price/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert Decimal(str(response.json()["data"])) == Decimal("123.45")


# Retrieve the price of an Order-other order whose UUID does not exist.
# Expect status 0 with data "-1.0".
def test_oro_12_c():
    response = api(S, "GET", f"{BASE}/price/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] == "-1.0"


# --- GET /order/orderPay/{orderId} --------------------------------------------------------------

# Pay an own unpaid Order-other order.
# Expect the order returned and stored with status PAID (1).
def test_oro_13_a(mongo, request):
    created, _ = own_order(request, mongo, tag("ORO-13-A"), status=0)

    response = api(S, "GET", f"{BASE}/orderPay/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"] or {}
    assert (data.get("id"), data.get("status")) == (created["id"], 1)
    assert stored_order(mongo, created["id"])["status"] == 1


# Pay an Order-other order whose UUID does not exist.
# Expect status 0 with null data.
def test_oro_13_e():
    response = api(S, "GET", f"{BASE}/orderPay/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
