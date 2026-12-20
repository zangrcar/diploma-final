"""Train service: 12 regression scenarios."""
from client import api
from contract import validate_response
from fixtures import TRN, tag

S = "train"


# --- Test data helpers -----------------------------------------------------------------

def own_train(request, mongo, train_id, create=True):
    """Own train type 300/60/180; deleted after the test."""
    train = {"id": train_id, "economyClass": 300, "confortClass": 60, "averageSpeed": 180}
    request.addfinalizer(lambda: mongo("train").trainType.delete_many({"_id": train_id}))
    if create:
        setup = api(S, "POST", TRN, train)
        assert setup.json()["status"] == 1, setup.text
    return train


def capacities(doc):
    doc = doc or {}
    return doc.get("economyClass"), doc.get("confortClass"), doc.get("averageSpeed")


def stored(mongo, train_id):
    return mongo("train").trainType.find_one({"_id": train_id})


# --- GET /trains -----------------------------------------------------------------------------

# List all train types.
# Verify that the seed type ZhiDa is returned with its capacities and average speed.
def test_trn_01_a():
    response = api(S, "GET", TRN)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {t["id"]: capacities(t) for t in response.json()["data"]}
    assert got.get("ZhiDa") == (2147483647, 2147483647, 120)


# --- PUT /trains -----------------------------------------------------------------------------

# Update the capacities and speed of an own train type.
# Expect data true and the new values persisted in the database.
def test_trn_02_a(mongo, request):
    train = own_train(request, mongo, tag("TRN-02-A") + "tt")

    response = api(S, "PUT", TRN, {"id": train["id"], "economyClass": 320, "confortClass": 70,
                                   "averageSpeed": 210})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] is True
    assert capacities(stored(mongo, train["id"])) == (320, 70, 210)


# Update an own train type with only its ID.
# Verify through a readback that omitted capacities and speed default to 0.
def test_trn_02_b(mongo, request):
    train = own_train(request, mongo, tag("TRN-02-B") + "tt")

    # Omitted primitive int fields default to 0.
    response = api(S, "PUT", TRN, {"id": train["id"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] is True
    readback = api(S, "GET", f"{TRN}/{train['id']}")
    assert readback.status_code == 200
    validate_response(S, readback)
    assert readback.json()["status"] == 1
    assert capacities(readback.json()["data"]) == (0, 0, 0)


# Update a train type whose ID does not exist.
# Expect a controlled failure (status 0, data false) and no record created.
def test_trn_02_c(mongo, request):
    train = own_train(request, mongo, tag("TRN-02-C") + "tt", create=False)

    response = api(S, "PUT", TRN, train)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is False
    assert mongo("train").trainType.count_documents({"_id": train["id"]}) == 0


# --- POST /trains ----------------------------------------------------------------------------

# Create a train type with ID, both capacities and speed.
# Verify that the stored record equals the request.
def test_trn_03_a(mongo, request):
    train = own_train(request, mongo, tag("TRN-03-A") + "tt", create=False)

    response = api(S, "POST", TRN, train)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert capacities(stored(mongo, train["id"])) == (300, 60, 180)


# Create a train type with only its ID.
# Verify that capacities and speed are stored with the default value 0.
def test_trn_03_b(mongo, request):
    train = own_train(request, mongo, tag("TRN-03-B") + "tt", create=False)

    response = api(S, "POST", TRN, {"id": train["id"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert capacities(stored(mongo, train["id"])) == (0, 0, 0)


# Create a train type with an ID that already exists.
# Expect a rejection (status 0) and the stored values left unchanged.
def test_trn_03_c(mongo, request):
    train = own_train(request, mongo, tag("TRN-03-C") + "tt")

    response = api(S, "POST", TRN, {"id": train["id"], "economyClass": 999, "confortClass": 999,
                                    "averageSpeed": 999})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert capacities(stored(mongo, train["id"])) == (300, 60, 180)


# Create a train type with an empty ID, violating the documented minimum length.
# Expect a documented HTTP 400 naming the field id and no record created.
def test_trn_03_d(mongo, request):
    request.addfinalizer(lambda: mongo("train").trainType.delete_many({"_id": ""}))

    # Empty id violates minLength 1.
    response = api(S, "POST", TRN, {"id": "", "economyClass": 300, "confortClass": 60, "averageSpeed": 180})

    assert response.status_code == 400
    validate_response(S, response)
    assert "id" in [e.get("field") for e in response.json().get("errors") or []]
    assert mongo("train").trainType.count_documents({"_id": ""}) == 0


# --- GET /trains/{id} ------------------------------------------------------------------------

# Retrieve the known seed train type DongCheOne by its ID.
# Expect its ID and average speed 180.
def test_trn_04_a():
    response = api(S, "GET", f"{TRN}/DongCheOne")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["id"], data["averageSpeed"]) == ("DongCheOne", 180)


# Retrieve a train type whose ID does not exist.
# Expect status 0 with null data.
def test_trn_04_c():
    response = api(S, "GET", f"{TRN}/{tag('TRN-04-C')}unknown")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /trains/{id} ---------------------------------------------------------------------

# Delete an own train type.
# Expect data true and the record removed from the database.
def test_trn_05_a(mongo, request):
    train = own_train(request, mongo, tag("TRN-05-A") + "tt")

    response = api(S, "DELETE", f"{TRN}/{train['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] is True
    assert mongo("train").trainType.count_documents({"_id": train["id"]}) == 0


# Delete a train type whose ID does not exist.
# Expect a controlled failure and an unchanged train type count.
def test_trn_05_c(mongo):
    before = mongo("train").trainType.count_documents({})

    response = api(S, "DELETE", f"{TRN}/{tag('TRN-05-C')}unknown")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo("train").trainType.count_documents({}) == before
