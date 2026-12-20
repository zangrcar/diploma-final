"""Security service: 12 regression scenarios.

check(): orderInOneHour and totalValid are the sums of the Order and Order-other counters
(boughtDate after now - 1 h; valid = status 0/1/2); the check fails if a sum is greater than its limit.
"""
import datetime as dt
import uuid

from client import api
from contract import validate_response
from fixtures import account_orders_cleanup, add_order, ms, security_limits, tag

S = "security"
SEC = "/api/v1/securityservice/securityConfigs"
LIMIT_HOUR, LIMIT_VALID = 2, 3
TRAIN = {"order": "G1234", "order-other": "Z1234"}


# --- Test data helpers -----------------------------------------------------------------

def own_config(request, mongo, prefix, create=True):
    """Own security configuration {name, value 7, description}. Returns (created config or None, body)."""
    name = prefix + "sec"
    config = {"name": name, "value": "7", "description": "tcl4 fixture"}
    request.addfinalizer(lambda: mongo("security").security_config.delete_many({"name": name}))
    if not create:
        return None, config
    setup = api(S, "POST", SEC, config)
    assert setup.json()["status"] == 1, setup.text
    return setup.json()["data"], config


def stored(mongo, name):
    """(value, description) of the stored configuration, or None."""
    d = mongo("security").security_config.find_one({"name": name})
    return None if d is None else (d.get("value"), d.get("description"))


def fields(d):
    d = d or {}
    return d.get("id"), d.get("name"), d.get("value"), d.get("description")


def account_orders(request, mongo, prefix, account, specs):
    """Orders of one account split across Order and Order-other; specs: (service, minutes ago, status)."""
    for service in ("order", "order-other"):
        account_orders_cleanup(request, mongo, service, account)
    now = dt.datetime.now(dt.timezone.utc)
    for i, (service, minutes, status) in enumerate(specs):
        add_order(request, mongo, service, account, TRAIN[service], status=status, seatNumber=str(i + 1),
                  boughtDate=ms(now - dt.timedelta(minutes=minutes)), contactsName=f"P{i} {prefix}")


# --- GET /securityConfigs ------------------------------------------------------------------------

# List all security configurations.
# Verify that the seed threshold max_order_1_hour is returned with its seed value.
def test_sec_01_a():
    response = api(S, "GET", SEC)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {x["name"]: x.get("value") for x in response.json()["data"]}
    assert got.get("max_order_1_hour") == "2147483647"


# --- PUT /securityConfigs ------------------------------------------------------------------------

# Modify the value and description of an own security configuration.
# Verify that the new values are returned and stored and the ID is kept.
def test_sec_02_a(mongo, request):
    created, config = own_config(request, mongo, tag("SEC-02-A"))

    response = api(S, "PUT", SEC, {"id": created["id"], "name": config["name"], "value": "9",
                                   "description": "tcl4 v2"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (created["id"], config["name"], "9", "tcl4 v2")
    assert stored(mongo, config["name"]) == ("9", "tcl4 v2")


# Modify an own security configuration without description.
# Verify that the stored description is removed (null).
def test_sec_02_b(mongo, request):
    created, config = own_config(request, mongo, tag("SEC-02-B"))

    # description omitted: removed (null).
    response = api(S, "PUT", SEC, {"id": created["id"], "name": config["name"], "value": "9"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (created["id"], config["name"], "9", None)
    assert stored(mongo, config["name"]) == ("9", None)


# Modify a security configuration whose ID does not exist.
# Expect status 0 and nothing created under the name.
def test_sec_02_c(mongo, request):
    _, config = own_config(request, mongo, tag("SEC-02-C"), create=False)

    response = api(S, "PUT", SEC, {"id": str(uuid.uuid4()), **config})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert stored(mongo, config["name"]) is None


# --- POST /securityConfigs -----------------------------------------------------------------------

# Create a security configuration with a client-supplied ID.
# Expect the values to be stored and a newly generated ID to be returned.
def test_sec_03_a(mongo, request):
    _, config = own_config(request, mongo, tag("SEC-03-A"), create=False)
    sent = str(uuid.uuid4())

    response = api(S, "POST", SEC, {"id": sent, **config})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert stored(mongo, config["name"]) == (config["value"], config["description"])
    # The supplied id is ignored; a new UUID is generated.
    assert response.json()["data"].get("id") != sent


# Create a security configuration with only name and value.
# Expect the values to be stored without a description.
def test_sec_03_b(mongo, request):
    _, config = own_config(request, mongo, tag("SEC-03-B"), create=False)

    response = api(S, "POST", SEC, {"name": config["name"], "value": config["value"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"])[1:] == (config["name"], config["value"], None)
    assert stored(mongo, config["name"]) == (config["value"], None)


# Create a security configuration with a name that already exists.
# Expect status 0, still one record and the original value kept.
def test_sec_03_c(mongo, request):
    _, config = own_config(request, mongo, tag("SEC-03-C"))

    response = api(S, "POST", SEC, {**config, "value": "99"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    count = mongo("security").security_config.count_documents({"name": config["name"]})
    assert (count, stored(mongo, config["name"])[0]) == (1, config["value"])


# --- DELETE /securityConfigs/{id} ----------------------------------------------------------------

# Delete an own security configuration.
# Expect the deleted ID as data, the record removed and the seed thresholds kept.
def test_sec_04_a(mongo, request):
    created, config = own_config(request, mongo, tag("SEC-04-A"))

    response = api(S, "DELETE", f"{SEC}/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == created["id"]
    assert stored(mongo, config["name"]) is None
    assert stored(mongo, "max_order_1_hour") is not None


# Delete a security configuration ID that is not present.
# Expect a reported success with the ID echoed and an unchanged count.
def test_sec_04_c(mongo):
    config_id = str(uuid.uuid4())
    before = mongo("security").security_config.count_documents({})

    # Deleting an absent id reports success.
    response = api(S, "DELETE", f"{SEC}/{config_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == config_id
    assert mongo("security").security_config.count_documents({}) == before


# --- GET /securityConfigs/{accountId} (check) ----------------------------------------------------

# Check an account whose combined Order and Order-other counters equal both
# temporarily lowered limits (2 recent, 3 valid).
# Expect the check to pass, because only counts above a limit are rejected.
def test_sec_05_a(mongo, request):
    account = str(uuid.uuid4())
    # Combined counters exactly at both limits: recent 1 + 1 = 2, valid 2 + 1 = 3.
    account_orders(request, mongo, tag("SEC-05-A"), account,
                   [("order", 10, 0), ("order", 180, 2), ("order-other", 20, 1)])
    security_limits(request, mongo, hour=LIMIT_HOUR, valid=LIMIT_VALID)

    response = api(S, "GET", f"{SEC}/{account}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == account


# Check an account where only the combined last-hour order count exceeds its limit,
# although neither order service exceeds it alone.
# Expect the check to fail (status 0).
def test_sec_05_c1(mongo, request):
    account = str(uuid.uuid4())
    # Only the combined last-hour count exceeds its limit: recent 1 + 2 = 3 > 2, valid 0.
    account_orders(request, mongo, tag("SEC-05-C1"), account,
                   [("order", 5, 4), ("order-other", 10, 4), ("order-other", 15, 4)])
    security_limits(request, mongo, hour=LIMIT_HOUR, valid=LIMIT_VALID)

    response = api(S, "GET", f"{SEC}/{account}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] == account


# Check an account where only the combined valid-order count exceeds its limit,
# although neither order service exceeds it alone.
# Expect the check to fail (status 0).
def test_sec_05_c2(mongo, request):
    account = str(uuid.uuid4())
    # Only the combined valid-order count exceeds its limit: valid 2 + 2 = 4 > 3, recent 0.
    account_orders(request, mongo, tag("SEC-05-C2"), account,
                   [("order", 120, 0), ("order", 180, 1), ("order-other", 240, 0), ("order-other", 300, 2)])
    security_limits(request, mongo, hour=LIMIT_HOUR, valid=LIMIT_VALID)

    response = api(S, "GET", f"{SEC}/{account}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] == account
