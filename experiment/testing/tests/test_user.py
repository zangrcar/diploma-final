"""User service: 8 regression scenarios (USR-02-B is the included conditional scenario).

updateUser() replaces the whole record found by userName and keeps the original userId.
"""
import uuid

from client import api
from contract import validate_response
from fixtures import tag

S = "user"
US = "/api/v1/userservice/users"
SEED_ID, SEED_NAME, SEED_EMAIL = "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f", "fdse_microservice", \
    "fdse_microservice@163.com"


# --- Test data helpers -----------------------------------------------------------------

def own_user(request, mongo, prefix):
    """Dedicated user inserted directly (registration needs the excluded auth service); deleted after the test."""
    uid = uuid.uuid4()
    name = prefix + "user"
    request.addfinalizer(lambda: mongo("user").user.delete_many({"$or": [{"userName": name}, {"userId": uid}]}))
    mongo("user").user.insert_one({"_class": "user.entity.User", "userId": uid, "userName": name,
                                   "password": "tcl4-fixture", "gender": 1, "documentType": 1,
                                   "documentNum": prefix.upper(), "email": f"{name}@tcl4.invalid"})
    return {"userId": str(uid), "userName": name}


def projection(d):
    d = d or {}
    return (d.get("userId"), d.get("userName"), d.get("gender"), d.get("documentType"), d.get("documentNum"),
            d.get("email"))


def stored_users(mongo, name):
    return list(mongo("user").user.find({"userName": name}))


def stored_values(docs):
    return [(str(d["userId"]), d["gender"], d["documentType"], d["documentNum"], d["email"]) for d in docs]


# --- GET /users ----------------------------------------------------------------------------------

# List all users.
# Verify that the seed user is returned with its user name and email.
def test_usr_01_a():
    response = api(S, "GET", US)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {u["userId"]: (u.get("userName"), u.get("email")) for u in response.json()["data"]}
    assert got.get(SEED_ID) == (SEED_NAME, SEED_EMAIL)


# --- PUT /users ----------------------------------------------------------------------------------

# Update a dedicated user located by user name.
# Verify that the new values are returned and stored, while the userId is kept
# and only one record exists for the user name.
def test_usr_02_a(mongo, request):
    prefix = tag("USR-02-A")
    user = own_user(request, mongo, prefix)
    new = {"userId": user["userId"], "userName": user["userName"], "password": "tcl4-new", "gender": 2,
           "documentType": 2, "documentNum": prefix.upper() + "B", "email": f"{user['userName']}.v2@tcl4.invalid"}

    response = api(S, "PUT", US, new)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert projection(response.json()["data"]) == \
        (user["userId"], user["userName"], 2, 2, new["documentNum"], new["email"])
    assert stored_values(stored_users(mongo, user["userName"])) == \
        [(user["userId"], 2, 2, new["documentNum"], new["email"])]


# Update a dedicated user without the optional userId.
# Verify that the user is found by user name, keeps its original userId and
# the complete record, including the password, is stored.
def test_usr_02_b(mongo, request):
    prefix = tag("USR-02-B")
    user = own_user(request, mongo, prefix)
    # userId omitted: the user is found by userName and keeps its original userId.
    new = {"userName": user["userName"], "password": "tcl4-new", "gender": 2, "documentType": 2,
           "documentNum": prefix.upper() + "C", "email": f"{user['userName']}.v3@tcl4.invalid"}

    response = api(S, "PUT", US, new)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert projection(response.json()["data"]) == \
        (user["userId"], user["userName"], 2, 2, new["documentNum"], new["email"])
    docs = stored_users(mongo, user["userName"])
    assert stored_values(docs) == [(user["userId"], 2, 2, new["documentNum"], new["email"])]
    # Complete record: the new password is stored (its value is never put into a message).
    assert [d.get("password") == new["password"] for d in docs] == [True]


# Update a user whose user name does not exist.
# Expect status 0 with null data and no user created.
def test_usr_02_c(mongo, request):
    name = tag("USR-02-C") + "nouser"
    request.addfinalizer(lambda: mongo("user").user.delete_many({"userName": name}))

    response = api(S, "PUT", US, {"userName": name, "password": "x", "gender": 1, "documentType": 1,
                                  "documentNum": "X", "email": f"{name}@tcl4.invalid"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
    assert mongo("user").user.find_one({"userName": name}) is None


# --- GET /users/{userName} -----------------------------------------------------------------------

# Retrieve the known seed user by its user name.
# Expect the seed userId and email.
def test_usr_03_a():
    response = api(S, "GET", f"{US}/{SEED_NAME}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["userId"], data["email"]) == (SEED_ID, SEED_EMAIL)


# Retrieve a user whose user name does not exist.
# Expect status 0 with null data.
def test_usr_03_c():
    response = api(S, "GET", f"{US}/{tag('USR-03-C')}nouser")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- GET /users/id/{userId} ----------------------------------------------------------------------

# Retrieve the known seed user by its userId.
# Expect the seed user name and email.
def test_usr_04_a():
    response = api(S, "GET", f"{US}/id/{SEED_ID}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["userName"], data["email"]) == (SEED_NAME, SEED_EMAIL)


# Retrieve a user whose userId does not exist.
# Expect status 0 with null data.
def test_usr_04_c():
    response = api(S, "GET", f"{US}/id/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
