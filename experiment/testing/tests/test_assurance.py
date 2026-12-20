"""Assurance service: 17 regression scenarios.

A single assurance type exists: TRAFFIC_ACCIDENT (index 1, price 3.0). ASR-01-C is the additional scenario
approved on 2026-12-15.
"""
import uuid

from client import api
from contract import validate_response

S = "assurance"
AS = "/api/v1/assuranceservice"


# --- Test data helpers -----------------------------------------------------------------

def assurance_cleanup(request, mongo, order_id):
    """Delete all assurances of the order id after the test."""
    order_uuid = uuid.UUID(order_id)
    request.addfinalizer(lambda: mongo("assurance").assurance.delete_many({"orderId": order_uuid}))


def own_assurance(request, mongo):
    """Type-1 assurance for a random order id. Returns (created assurance, order id)."""
    order_id = str(uuid.uuid4())
    assurance_cleanup(request, mongo, order_id)
    response = api(S, "GET", f"{AS}/assurances/1/{order_id}")
    assert response.json()["status"] == 1, f"fixture creation failed: {response.text}"
    return response.json()["data"], order_id


def by_order(mongo, order_id):
    return list(mongo("assurance").assurance.find({"orderId": uuid.UUID(order_id)}))


# --- GET /assurances ----------------------------------------------------------------------

# List all assurances.
# Verify that an own assurance is returned with type index 1 and price 3.0.
def test_asr_01_a(mongo, request):
    created, order_id = own_assurance(request, mongo)

    response = api(S, "GET", AS + "/assurances")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    mine = [(x.get("orderId"), x.get("typeIndex"), x.get("typePrice"))
            for x in response.json()["data"] if x.get("id") == created["id"]]
    assert mine == [(order_id, 1, 3.0)]


# List assurances when the collection is empty (canonical snapshot state).
# Expect the documented business failure: status 0 with data present and null.
def test_asr_01_c(mongo):
    # Precondition: the canonical snapshot has an empty assurance collection (nothing is deleted here).
    before = mongo("assurance").assurance.count_documents({})
    assert before == 0, (f"FIXTURE/STATE-INTEGRITY: assurance collection is not empty ({before} records); "
                         "the scenario relies on the canonical empty collection and never deletes records")

    response = api(S, "GET", AS + "/assurances")

    assert response.status_code == 200
    validate_response(S, response)
    body = response.json()
    assert body["status"] == 0
    # data must be present and null (the message text is not contractual).
    assert "data" in body and body["data"] is None
    assert mongo("assurance").assurance.count_documents({}) == 0


# --- GET /assurances/{typeIndex}/{orderId} (create) ------------------------------------------

# Create a type-1 assurance for a new order ID.
# Expect one stored TRAFFIC_ACCIDENT assurance for the order.
def test_asr_02_a(mongo, request):
    order_id = str(uuid.uuid4())
    assurance_cleanup(request, mongo, order_id)

    response = api(S, "GET", f"{AS}/assurances/1/{order_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"].get("orderId") == order_id
    assert [d.get("type") for d in by_order(mongo, order_id)] == ["TRAFFIC_ACCIDENT"]


# Create a second assurance for an order that already has one.
# Expect status 0 and still one assurance for the order.
def test_asr_02_c(mongo, request):
    _, order_id = own_assurance(request, mongo)

    response = api(S, "GET", f"{AS}/assurances/1/{order_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(by_order(mongo, order_id)) == 1


# Create an assurance with type index 0, which is not an assurance type.
# Expect a business failure under HTTP 200 and no assurance created.
def test_asr_02_d(mongo, request):
    order_id = str(uuid.uuid4())
    assurance_cleanup(request, mongo, order_id)

    # typeIndex 0 is not an assurance type.
    response = api(S, "GET", f"{AS}/assurances/0/{order_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(by_order(mongo, order_id)) == 0


# --- PATCH /assurances/{assuranceId}/{orderId}/{typeIndex} -----------------------------------

# Modify an own assurance with the only valid type 1.
# Expect success with the type and the original order ID kept.
def test_asr_03_a(mongo, request):
    created, order_id = own_assurance(request, mongo)

    # Only one type exists, so an actual type change is not observable.
    response = api(S, "PATCH", f"{AS}/assurances/{created['id']}/{order_id}/1")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"] or {}
    assert (data.get("id"), data.get("orderId"), data.get("type")) == (created["id"], order_id, "TRAFFIC_ACCIDENT")
    assert [(d.get("type"), str(d.get("orderId"))) for d in by_order(mongo, order_id)] == \
        [("TRAFFIC_ACCIDENT", order_id)]


# Modify an assurance whose ID does not exist.
# Expect status 0 and nothing created for the order ID.
def test_asr_03_c(mongo, request):
    order_id = str(uuid.uuid4())
    assurance_cleanup(request, mongo, order_id)

    response = api(S, "PATCH", f"{AS}/assurances/{uuid.uuid4()}/{order_id}/1")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(by_order(mongo, order_id)) == 0


# Modify an own assurance with type index 0.
# Expect status 0 and the stored assurance unchanged.
def test_asr_03_d(mongo, request):
    created, order_id = own_assurance(request, mongo)
    before = [dict(d) for d in by_order(mongo, order_id)]

    response = api(S, "PATCH", f"{AS}/assurances/{created['id']}/{order_id}/0")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert [dict(d) for d in by_order(mongo, order_id)] == before


# --- GET /assurances/types --------------------------------------------------------------------

# List the assurance types.
# Verify that type index 1 is present once with its name and price 3.0.
def test_asr_04_a():
    response = api(S, "GET", AS + "/assurances/types")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # Type index 1 is present exactly once (additional types would not fail the test).
    known = [(t.get("name"), t.get("price")) for t in response.json()["data"] if t.get("index") == 1]
    assert known == [("Traffic Accident Assurance", 3.0)]


# --- DELETE /assurances/orderid/{orderId} -----------------------------------------------------

# Delete the assurance of an own order by order ID.
# Expect no assurance left for the order.
def test_asr_05_a(mongo, request):
    _, order_id = own_assurance(request, mongo)

    response = api(S, "DELETE", f"{AS}/assurances/orderid/{order_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert len(by_order(mongo, order_id)) == 0


# Delete assurances by an order ID without assurances.
# Expect status 1 and an unchanged assurance count.
def test_asr_05_c(mongo):
    before = mongo("assurance").assurance.count_documents({})

    response = api(S, "DELETE", f"{AS}/assurances/orderid/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert mongo("assurance").assurance.count_documents({}) == before


# --- GET /assurances/assuranceid/{assuranceId} ------------------------------------------------

# Retrieve an own assurance by its ID.
# Expect its order ID and type TRAFFIC_ACCIDENT.
def test_asr_06_a(mongo, request):
    created, order_id = own_assurance(request, mongo)

    response = api(S, "GET", f"{AS}/assurances/assuranceid/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("orderId"), data.get("type")) == (order_id, "TRAFFIC_ACCIDENT")


# Retrieve an assurance whose ID does not exist.
# Expect status 0 with null data.
def test_asr_06_c():
    response = api(S, "GET", f"{AS}/assurances/assuranceid/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /assurances/assuranceid/{assuranceId} ---------------------------------------------

# Delete an own assurance by its ID.
# Expect the record to be removed.
def test_asr_07_a(mongo, request):
    created, order_id = own_assurance(request, mongo)

    response = api(S, "DELETE", f"{AS}/assurances/assuranceid/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert len(by_order(mongo, order_id)) == 0


# Delete an assurance ID that is not present.
# Expect status 1 and an unchanged assurance count.
def test_asr_07_c(mongo):
    before = mongo("assurance").assurance.count_documents({})

    response = api(S, "DELETE", f"{AS}/assurances/assuranceid/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert mongo("assurance").assurance.count_documents({}) == before


# --- GET /assurance/orderid/{orderId} ---------------------------------------------------------

# Retrieve the assurance of an own order by order ID.
# Expect the own assurance ID and type.
def test_asr_08_a(mongo, request):
    created, order_id = own_assurance(request, mongo)

    response = api(S, "GET", f"{AS}/assurance/orderid/{order_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("id"), data.get("type")) == (created["id"], "TRAFFIC_ACCIDENT")


# Retrieve the assurance of an unknown order ID.
# Expect status 0 with null data.
def test_asr_08_c():
    response = api(S, "GET", f"{AS}/assurance/orderid/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
