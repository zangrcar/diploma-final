"""Contacts service: 18 regression scenarios.

Contacts.equals() compares name, accountId, documentNumber, phoneNumber and documentType;
documentType defaults to 0; the admin create replaces the supplied id with a generated UUID.
"""
import uuid

from client import api
from contract import validate_response
from fixtures import CON, tag

S = "contacts"
SEED_ACCOUNT, SEED_NAME, SEED_DOC = "4d2a46c7-71cb-4cf1-b5bb-b68406d9da6f", "Contacts_One", "DocumentNumber_One"
FIELDS = ("id", "accountId", "name", "documentType", "documentNumber", "phoneNumber")


# --- Test data helpers -----------------------------------------------------------------

def seed_contact_id(mongo):
    """The seed contact id is random per snapshot; it is discovered by the stable key (account + name)."""
    d = mongo("contacts").contacts.find_one({"accountId": uuid.UUID(SEED_ACCOUNT), "name": SEED_NAME})
    assert d is not None, "seed contact Contacts_One missing (environment not at the canonical snapshot)"
    return str(d["_id"])


def new_account(request, mongo):
    """Fresh account id; all its contacts are deleted after the test."""
    account = str(uuid.uuid4())
    account_uuid = uuid.UUID(account)
    request.addfinalizer(lambda: mongo("contacts").contacts.delete_many({"accountId": account_uuid}))
    return account


def contact_body(prefix, account, suffix=""):
    return {"accountId": account, "name": f"Passenger {prefix}{suffix}", "documentType": 1,
            "documentNumber": f"DOC{prefix}{suffix}", "phoneNumber": "0123456789"}


def own_contact(request, mongo, prefix, account=None, suffix=""):
    """Contact created through POST /contacts. Returns (created contact, request body)."""
    account = account or new_account(request, mongo)
    contact = contact_body(prefix, account, suffix)
    setup = api(S, "POST", CON, contact)
    assert setup.json()["status"] == 1, setup.text
    return setup.json()["data"], contact


def stored(mongo, contact_id):
    d = mongo("contacts").contacts.find_one({"_id": uuid.UUID(contact_id)})
    if d is None:
        return None
    return {k: (str(d[k]) if k == "accountId" else d.get(k))
            for k in ("accountId", "name", "documentType", "documentNumber", "phoneNumber")}


def contacts_of(mongo, account):
    return list(mongo("contacts").contacts.find({"accountId": uuid.UUID(account)}))


def fields(d, names=FIELDS):
    return tuple((d or {}).get(n) for n in names)


# --- GET /contacts -------------------------------------------------------------------------------

# List all contacts.
# Verify that the seed contact Contacts_One is returned with its account and document.
def test_con_01_a(mongo):
    seed_id = seed_contact_id(mongo)

    response = api(S, "GET", CON)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    got = {x["id"]: (x.get("accountId"), x.get("name"), x.get("documentNumber")) for x in response.json()["data"]}
    assert got.get(seed_id) == (SEED_ACCOUNT, SEED_NAME, SEED_DOC)


# --- PUT /contacts -------------------------------------------------------------------------------

# Modify the name, document and phone of an own contact.
# Verify that the new values are returned and stored and the account is kept.
def test_con_02_a(mongo, request):
    created, contact = own_contact(request, mongo, tag("CON-02-A"))
    new = {"id": created["id"], "accountId": contact["accountId"], "name": contact["name"] + " v2",
           "documentType": 2, "documentNumber": contact["documentNumber"] + "B", "phoneNumber": "9876543210"}

    response = api(S, "PUT", CON, new)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == tuple(new[k] for k in FIELDS)
    doc = stored(mongo, created["id"])
    assert doc == {k: new[k] for k in doc}


# Modify an own contact with only its ID and name.
# Verify that documentType defaults to 0, document and phone become null,
# and the account is kept.
def test_con_02_b(mongo, request):
    created, contact = own_contact(request, mongo, tag("CON-02-B"))

    # documentType defaults to 0; documentNumber and phoneNumber are overwritten with null; account kept.
    response = api(S, "PUT", CON, {"id": created["id"], "name": contact["name"]})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"]) == (created["id"], contact["accountId"], contact["name"], 0, None, None)
    doc = stored(mongo, created["id"])
    assert (doc["documentType"], doc["documentNumber"], doc["phoneNumber"], doc["accountId"]) == \
        (0, None, None, contact["accountId"])


# Modify a contact whose UUID does not exist.
# Expect a controlled failure and nothing stored for the account.
def test_con_02_c(mongo, request):
    account = new_account(request, mongo)

    response = api(S, "PUT", CON, {"id": str(uuid.uuid4()), **contact_body(tag("CON-02-C"), account)})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(contacts_of(mongo, account)) == 0


# Modify an own contact with an empty name, violating the minimum length.
# Expect a documented HTTP 400 naming name and the stored contact unchanged.
def test_con_02_d(mongo, request):
    created, contact = own_contact(request, mongo, tag("CON-02-D"))

    response = api(S, "PUT", CON, {"id": created["id"], **contact, "name": ""})

    assert response.status_code == 400
    validate_response(S, response)
    assert "name" in [e.get("field") for e in response.json().get("errors") or []]
    assert stored(mongo, created["id"])["name"] == contact["name"]


# --- POST /contacts ------------------------------------------------------------------------------

# Create a full valid contact with a client-supplied ID.
# Expect HTTP 201, a generated ID (the request ID is ignored) and one stored contact.
def test_con_03_a(mongo, request):
    account = new_account(request, mongo)
    sent = str(uuid.uuid4())
    contact = {"id": sent, **contact_body(tag("CON-03-A"), account)}

    response = api(S, "POST", CON, contact)

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    # The request id is ignored; the service generates the id.
    assert data.get("id") != sent
    docs = contacts_of(mongo, account)
    assert [(d["name"], d["documentType"], d["documentNumber"], d["phoneNumber"]) for d in docs] == \
        [(contact["name"], 1, contact["documentNumber"], contact["phoneNumber"])]
    assert data.get("id") == (str(docs[0]["_id"]) if docs else None)


# Create a contact with only account and name.
# Verify that documentType defaults to 0 and is stored.
def test_con_03_b(mongo, request):
    prefix = tag("CON-03-B")
    account = new_account(request, mongo)

    response = api(S, "POST", CON, {"accountId": account, "name": f"Passenger {prefix}"})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert fields(response.json()["data"], ("accountId", "name", "documentType")) == \
        (account, f"Passenger {prefix}", 0)
    assert [d["documentType"] for d in contacts_of(mongo, account)] == [0]


# Create a contact with the same business data for the same account.
# Expect a rejection (HTTP 201, status 0) and still one contact for the account.
def test_con_03_c(mongo, request):
    _, contact = own_contact(request, mongo, tag("CON-03-C"))

    # Same business data for the same account (Contacts.equals).
    response = api(S, "POST", CON, contact)

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(contacts_of(mongo, contact["accountId"])) == 1


# Create a contact with an empty name.
# Expect a documented HTTP 400 naming name and no contact for the account.
def test_con_03_d(mongo, request):
    account = new_account(request, mongo)

    response = api(S, "POST", CON, {**contact_body(tag("CON-03-D"), account), "name": ""})

    assert response.status_code == 400
    validate_response(S, response)
    assert "name" in [e.get("field") for e in response.json().get("errors") or []]
    assert len(contacts_of(mongo, account)) == 0


# --- GET /contacts/{id} --------------------------------------------------------------------------

# Retrieve the seed contact by its ID (discovered by account and name).
# Expect the seed account, name and document number.
def test_con_04_a(mongo):
    seed_id = seed_contact_id(mongo)

    response = api(S, "GET", f"{CON}/{seed_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data["id"], data["accountId"], data["name"], data["documentNumber"]) == \
        (seed_id, SEED_ACCOUNT, SEED_NAME, SEED_DOC)


# Retrieve a contact whose UUID does not exist.
# Expect status 0 with null data.
def test_con_04_c():
    response = api(S, "GET", f"{CON}/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# --- DELETE /contacts/{contactsId} ---------------------------------------------------------------

# Delete an own contact.
# Expect the deleted ID as data, the contact removed and the seed contact kept.
def test_con_05_a(mongo, request):
    created, _ = own_contact(request, mongo, tag("CON-05-A"))

    response = api(S, "DELETE", f"{CON}/{created['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == created["id"]
    assert stored(mongo, created["id"]) is None
    assert mongo("contacts").contacts.find_one({"accountId": uuid.UUID(SEED_ACCOUNT), "name": SEED_NAME}) is not None


# Delete a contact UUID that is not present.
# Expect a reported success with the ID echoed and an unchanged contact count.
def test_con_05_c(mongo):
    contact_id = str(uuid.uuid4())
    before = mongo("contacts").contacts.count_documents({})

    # Deleting an absent id reports success.
    response = api(S, "DELETE", f"{CON}/{contact_id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == contact_id
    assert mongo("contacts").contacts.count_documents({}) == before


# --- POST /contacts/admin ------------------------------------------------------------------------

# Create a contact through the admin operation with a client-supplied ID.
# Expect HTTP 201 with null data and one stored contact whose ID was replaced
# by a generated UUID.
def test_con_06_a(mongo, request):
    account = new_account(request, mongo)
    sent = str(uuid.uuid4())
    contact = {"id": sent, **contact_body(tag("CON-06-A"), account)}

    response = api(S, "POST", CON + "/admin", contact)

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] is None
    # The controller replaces the supplied id with a generated UUID.
    assert [(d["name"], d["documentNumber"], d["phoneNumber"], str(d["_id"]) != sent)
            for d in contacts_of(mongo, account)] == \
        [(contact["name"], contact["documentNumber"], contact["phoneNumber"], True)]


# Create a contact through the admin operation with only account and name.
# Verify that documentType 0 and no document or phone are stored.
def test_con_06_b(mongo, request):
    prefix = tag("CON-06-B")
    account = new_account(request, mongo)

    response = api(S, "POST", CON + "/admin", {"accountId": account, "name": f"Passenger {prefix}"})

    assert response.status_code == 201
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert [(d["name"], d["documentType"], d.get("documentNumber"), d.get("phoneNumber"))
            for d in contacts_of(mongo, account)] == [(f"Passenger {prefix}", 0, None, None)]


# Create a contact through the admin operation with an empty name.
# Expect a documented HTTP 400 naming name and no contact for the account.
def test_con_06_d(mongo, request):
    account = new_account(request, mongo)

    response = api(S, "POST", CON + "/admin", {**contact_body(tag("CON-06-D"), account), "name": ""})

    assert response.status_code == 400
    validate_response(S, response)
    assert "name" in [e.get("field") for e in response.json().get("errors") or []]
    assert len(contacts_of(mongo, account)) == 0


# --- GET /contacts/account/{accountId} -----------------------------------------------------------

# List the contacts of an account that has two contacts.
# Expect exactly these two contacts; a contact of another account is excluded.
def test_con_07_a(mongo, request):
    prefix = tag("CON-07-A")
    account = new_account(request, mongo)
    first, _ = own_contact(request, mongo, prefix, account, "1")
    second, _ = own_contact(request, mongo, prefix, account, "2")
    own_contact(request, mongo, prefix, None, "3")   # another account: excluded

    response = api(S, "GET", f"{CON}/account/{account}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sorted(x["id"] for x in response.json()["data"]) == sorted([first["id"], second["id"]])


# List the contacts of an account without contacts.
# Expect status 1 with an empty list.
def test_con_07_d():
    response = api(S, "GET", f"{CON}/account/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] == []
