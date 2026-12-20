"""Config service: 13 regression scenarios."""
from client import api
from contract import validate_response
from fixtures import tag

S = "config"
CF = "/api/v1/configservice/configs"
SEED_NAME, SEED_VALUE = "DirectTicketAllocationProportion", "0.5"


# --- Test data helpers -----------------------------------------------------------------

def own_config(request, mongo, prefix, create=True):
    """Own configuration {name, value 0.25, description}; deleted after the test."""
    name = prefix + "cfg"
    config = {"name": name, "value": "0.25", "description": "tcl4 fixture"}
    request.addfinalizer(lambda: mongo("config").config.delete_many({"_id": name}))
    if create:
        setup = api(S, "POST", CF, config)
        assert setup.json()["status"] == 1, setup.text
    return config


def stored(mongo, name):
    """(value, description) of the stored configuration, or None."""
    d = mongo("config").config.find_one({"_id": name})
    return None if d is None else (d.get("value"), d.get("description"))


def fields(d):
    d = d or {}
    return d.get("name"), d.get("value"), d.get("description")


# --- GET /configs ----------------------------------------------------------------------------

# List all configurations.
# Verify that the seed DirectTicketAllocationProportion is returned with value 0.5.
def test_cfg_01_a():
    response = api(S, "GET", CF)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {x["name"]: x.get("value") for x in response.json()["data"]}
    assert got.get(SEED_NAME) == SEED_VALUE


# --- PUT /configs ----------------------------------------------------------------------------

# Update the value and description of an own configuration.
# Verify that the response and the stored record contain the new values.
def test_cfg_02_a(mongo, request):
    config = own_config(request, mongo, tag("CFG-02-A"))

    response = api(S, "PUT", CF, {**config, "value": "0.75", "description": "tcl4 fixture v2"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (config["name"], "0.75", "tcl4 fixture v2")
    assert stored(mongo, config["name"]) == ("0.75", "tcl4 fixture v2")


# Update an own configuration with only its name.
# Verify that the omitted value defaults to an empty string and is persisted.
def test_cfg_02_b(mongo, request):
    config = own_config(request, mongo, tag("CFG-02-B"))

    # value omitted: default "".
    response = api(S, "PUT", CF, {"name": config["name"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (config["name"], "", None)
    assert stored(mongo, config["name"])[0] == ""


# Update a configuration whose name does not exist.
# Expect a controlled failure and no configuration created.
def test_cfg_02_c(mongo, request):
    config = own_config(request, mongo, tag("CFG-02-C"), create=False)

    response = api(S, "PUT", CF, config)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert stored(mongo, config["name"]) is None


# Update a configuration with an empty name, violating the minimum length.
# Expect a documented HTTP 400 naming name and no record with an empty name.
def test_cfg_02_d(mongo, request):
    request.addfinalizer(lambda: mongo("config").config.delete_many({"_id": ""}))

    # Empty name violates minLength 1.
    response = api(S, "PUT", CF, {"name": "", "value": "0.75", "description": "tcl4"})

    assert response.status_code == 400
    validate_response(S, response)
    assert "name" in [e.get("field") for e in response.json().get("errors") or []]
    assert stored(mongo, "") is None


# --- POST /configs ---------------------------------------------------------------------------

# Create a configuration with name, value and description.
# Expect HTTP 201 and a stored record with the supplied values.
def test_cfg_03_a(mongo, request):
    config = own_config(request, mongo, tag("CFG-03-A"), create=False)

    response = api(S, "POST", CF, config)

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (config["name"], config["value"], config["description"])
    assert stored(mongo, config["name"]) == (config["value"], config["description"])


# Create a configuration with only its name.
# Verify that the omitted value defaults to an empty string and is persisted.
def test_cfg_03_b(mongo, request):
    config = own_config(request, mongo, tag("CFG-03-B"), create=False)

    response = api(S, "POST", CF, {"name": config["name"]})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (config["name"], "", None)
    assert (stored(mongo, config["name"]) or ("?",))[0] == ""


# Create a configuration with a name that already exists.
# Expect a rejection (HTTP 201, status 0) and the stored value left unchanged.
def test_cfg_03_c(mongo, request):
    config = own_config(request, mongo, tag("CFG-03-C"))

    response = api(S, "POST", CF, {**config, "value": "0.99"})

    # The controller always answers 201.
    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert stored(mongo, config["name"]) == (config["value"], config["description"])


# Create a configuration with an empty name.
# Expect a documented HTTP 400 naming name and nothing created.
def test_cfg_03_d(mongo, request):
    request.addfinalizer(lambda: mongo("config").config.delete_many({"_id": ""}))

    response = api(S, "POST", CF, {"name": "", "value": "0.25", "description": "tcl4"})

    assert response.status_code == 400
    validate_response(S, response)
    assert "name" in [e.get("field") for e in response.json().get("errors") or []]
    assert stored(mongo, "") is None


# --- GET /configs/{configName} ------------------------------------------------------------------

# Retrieve the known seed configuration by its name.
# Expect the seed value 0.5.
def test_cfg_04_a():
    response = api(S, "GET", f"{CF}/{SEED_NAME}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["name"], data["value"]) == (SEED_NAME, SEED_VALUE)


# Retrieve a configuration whose name does not exist.
# Expect status 0 with null data.
def test_cfg_04_c():
    response = api(S, "GET", f"{CF}/{tag('CFG-04-C')}unknown")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /configs/{configName} ---------------------------------------------------------------

# Delete an own configuration.
# Expect the deleted configuration returned, the record removed and the seed kept.
def test_cfg_05_a(mongo, request):
    config = own_config(request, mongo, tag("CFG-05-A"))

    response = api(S, "DELETE", f"{CF}/{config['name']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"] or {}
    assert (data.get("name"), data.get("value")) == (config["name"], config["value"])
    assert stored(mongo, config["name"]) is None
    seed = stored(mongo, SEED_NAME)
    assert (seed[0] if seed else None) == SEED_VALUE


# Delete a configuration whose name does not exist.
# Expect a controlled failure and an unchanged configuration count.
def test_cfg_05_c(mongo):
    before = mongo("config").config.count_documents({})

    response = api(S, "DELETE", f"{CF}/{tag('CFG-05-C')}unknown")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert mongo("config").config.count_documents({}) == before
