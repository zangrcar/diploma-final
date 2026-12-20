"""Price service: 15 regression scenarios (POST /prices is an upsert)."""
import uuid

from client import api
from contract import validate_response
from fixtures import PR, tag

S = "price"
SEED_ID = "b90a6ad7-ffad-4624-9655-48e9e185fa6c"
SEED_ROUTE, SEED_TRAIN, SEED_BASIC, SEED_FIRST = "0b23bd3e-876a-4af3-b920-c50a90c90b04", "ZhiDa", 0.35, 1.0
FIELDS = ("id", "routeId", "trainType", "basicPriceRate", "firstClassPriceRate")


# --- Test data helpers -----------------------------------------------------------------

def own_keys(request, mongo, prefix):
    """Unique (routeId, trainType); all price configs of the route are deleted after the test."""
    route, train = prefix + "route", prefix + "tt"
    request.addfinalizer(lambda: mongo("price").price_config.delete_many({"routeId": route}))
    return route, train


def own_price(request, mongo, prefix):
    """Own price configuration with rates 0.25 / 0.75."""
    route, train = own_keys(request, mongo, prefix)
    price = {"id": str(uuid.uuid4()), "routeId": route, "trainType": train, "basicPriceRate": 0.25,
             "firstClassPriceRate": 0.75}
    setup = api(S, "POST", PR, price)
    assert setup.json()["status"] == 1, setup.text
    return price


def stored(mongo, price_id):
    """(routeId, trainType, basicPriceRate, firstClassPriceRate) of the stored config, or None."""
    d = mongo("price").price_config.find_one({"_id": uuid.UUID(price_id)})
    if d is None:
        return None
    return d.get("routeId"), d.get("trainType"), d.get("basicPriceRate"), d.get("firstClassPriceRate")


def fields(d, names=FIELDS):
    return tuple((d or {}).get(n) for n in names)


# --- GET /prices -----------------------------------------------------------------------------

# List all price configurations.
# Verify that the seed configuration for ZhiDa is returned with rates 0.35 / 1.0.
def test_prc_01_a():
    response = api(S, "GET", PR)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {p["id"]: fields(p, FIELDS[1:]) for p in response.json()["data"]}
    assert got.get(SEED_ID) == (SEED_ROUTE, SEED_TRAIN, SEED_BASIC, SEED_FIRST)


# --- PUT /prices -----------------------------------------------------------------------------

# Update both rates of an own price configuration.
# Verify that the response and the stored record contain the new rates.
def test_prc_02_a(mongo, request):
    price = own_price(request, mongo, tag("PRC-02-A"))

    response = api(S, "PUT", PR, {**price, "basicPriceRate": 0.4, "firstClassPriceRate": 0.9})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (price["id"], price["routeId"], price["trainType"], 0.4, 0.9)
    assert stored(mongo, price["id"]) == (price["routeId"], price["trainType"], 0.4, 0.9)


# Update an own price configuration without the rates.
# Verify that the omitted rates default to 0 and are persisted.
def test_prc_02_b(mongo, request):
    price = own_price(request, mongo, tag("PRC-02-B"))

    # Rates omitted: primitive default 0.0.
    response = api(S, "PUT", PR, {"id": price["id"], "routeId": price["routeId"], "trainType": price["trainType"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (price["id"], price["routeId"], price["trainType"], 0.0, 0.0)
    assert stored(mongo, price["id"]) == (price["routeId"], price["trainType"], 0.0, 0.0)


# Update a price configuration whose UUID does not exist.
# Expect a controlled failure and no configuration created.
def test_prc_02_c(mongo, request):
    route, train = own_keys(request, mongo, tag("PRC-02-C"))

    response = api(S, "PUT", PR, {"id": str(uuid.uuid4()), "routeId": route, "trainType": train,
                                  "basicPriceRate": 0.25, "firstClassPriceRate": 0.75})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo("price").price_config.count_documents({"routeId": route}) == 0


# Update an own price configuration with a negative basic rate.
# Expect a documented HTTP 400 naming basicPriceRate and unchanged stored rates.
def test_prc_02_d(mongo, request):
    price = own_price(request, mongo, tag("PRC-02-D"))

    # Negative rate violates @DecimalMin(0.0).
    response = api(S, "PUT", PR, {**price, "basicPriceRate": -0.1})

    assert response.status_code == 400
    validate_response(S, response)
    assert "basicPriceRate" in [e.get("field") for e in response.json().get("errors") or []]
    assert stored(mongo, price["id"]) == (price["routeId"], price["trainType"], 0.25, 0.75)


# --- POST /prices (create or modify) -----------------------------------------------------------

# Create a price configuration with a new explicit UUID and all properties.
# Expect HTTP 201 and one stored record with the supplied ID and values.
def test_prc_03_a(mongo, request):
    route, train = own_keys(request, mongo, tag("PRC-03-A"))
    price_id = str(uuid.uuid4())

    response = api(S, "POST", PR, {"id": price_id, "routeId": route, "trainType": train,
                                   "basicPriceRate": 0.25, "firstClassPriceRate": 0.75})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (price_id, route, train, 0.25, 0.75)
    assert stored(mongo, price_id) == (route, train, 0.25, 0.75)


# Create a price configuration without ID and rates.
# Verify that one record with a generated ID and rates 0 is stored.
def test_prc_03_b(mongo, request):
    route, train = own_keys(request, mongo, tag("PRC-03-B"))

    # id and rates omitted: generated id, rates 0.0.
    response = api(S, "POST", PR, {"routeId": route, "trainType": train})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert fields(data, FIELDS[1:]) == (route, train, 0.0, 0.0)
    docs = list(mongo("price").price_config.find({"routeId": route}))
    assert [(d["trainType"], d["basicPriceRate"], d["firstClassPriceRate"]) for d in docs] == [(train, 0.0, 0.0)]
    assert data.get("id") == (str(docs[0]["_id"]) if docs else None)


# Submit a price configuration with an existing ID and new rates.
# Expect the existing record to be modified, without creating a duplicate.
def test_prc_03_c(mongo, request):
    price = own_price(request, mongo, tag("PRC-03-C"))

    # Existing id: modify branch.
    response = api(S, "POST", PR, {**price, "basicPriceRate": 0.4, "firstClassPriceRate": 0.9})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], ("id", "basicPriceRate", "firstClassPriceRate")) == (price["id"], 0.4, 0.9)
    assert stored(mongo, price["id"]) == (price["routeId"], price["trainType"], 0.4, 0.9)
    assert mongo("price").price_config.count_documents({"routeId": price["routeId"]}) == 1


# Submit an existing price configuration without the rates.
# Verify that the modified record stores the default rates 0.
def test_prc_03_d(mongo, request):
    price = own_price(request, mongo, tag("PRC-03-D"))

    response = api(S, "POST", PR, {"id": price["id"], "routeId": price["routeId"], "trainType": price["trainType"]})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], ("id", "basicPriceRate", "firstClassPriceRate")) == (price["id"], 0.0, 0.0)
    assert stored(mongo, price["id"]) == (price["routeId"], price["trainType"], 0.0, 0.0)


# Create a price configuration with a negative first-class rate.
# Expect a documented HTTP 400 naming firstClassPriceRate and nothing created.
def test_prc_03_e(mongo, request):
    route, train = own_keys(request, mongo, tag("PRC-03-E"))

    response = api(S, "POST", PR, {"id": str(uuid.uuid4()), "routeId": route, "trainType": train,
                                   "basicPriceRate": 0.25, "firstClassPriceRate": -1})

    assert response.status_code == 400
    validate_response(S, response)
    assert "firstClassPriceRate" in [e.get("field") for e in response.json().get("errors") or []]
    assert mongo("price").price_config.count_documents({"routeId": route}) == 0


# --- DELETE /prices --------------------------------------------------------------------------

# Delete an own price configuration using the full body.
# Expect the deleted configuration returned, the record removed and the seed kept.
def test_prc_04_a(mongo, request):
    price = own_price(request, mongo, tag("PRC-04-A"))

    response = api(S, "DELETE", PR, price)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], ("id", "routeId", "trainType")) == \
        (price["id"], price["routeId"], price["trainType"])
    assert stored(mongo, price["id"]) is None
    assert mongo("price").price_config.count_documents({"_id": uuid.UUID(SEED_ID)}) == 1


# Delete an own price configuration identified only by its ID.
# Expect the record to be removed.
def test_prc_04_b(mongo, request):
    price = own_price(request, mongo, tag("PRC-04-B"))

    # DELETE uses only the id.
    response = api(S, "DELETE", PR, {"id": price["id"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert (response.json()["data"] or {}).get("id") == price["id"]
    assert stored(mongo, price["id"]) is None


# Delete a price configuration whose UUID does not exist.
# Expect a controlled failure and an unchanged configuration count.
def test_prc_04_c(mongo):
    prefix = tag("PRC-04-C")
    before = mongo("price").price_config.count_documents({})

    response = api(S, "DELETE", PR, {"id": str(uuid.uuid4()), "routeId": prefix + "route",
                                     "trainType": prefix + "tt", "basicPriceRate": 0.25,
                                     "firstClassPriceRate": 0.75})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo("price").price_config.count_documents({}) == before


# --- GET /prices/{routeId}/{trainType} ----------------------------------------------------------

# Retrieve the price configuration of the known seed route and train type.
# Expect the seed configuration ID and rates 0.35 / 1.0.
def test_prc_05_a():
    response = api(S, "GET", f"{PR}/{SEED_ROUTE}/{SEED_TRAIN}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["id"], data["basicPriceRate"], data["firstClassPriceRate"]) == (SEED_ID, SEED_BASIC, SEED_FIRST)


# Retrieve the price configuration for a train type without configuration.
# Expect status 0 with null data.
def test_prc_05_c():
    response = api(S, "GET", f"{PR}/{SEED_ROUTE}/{tag('PRC-05-C')}tt")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
