"""Inside-payment service: 15 regression scenarios.

Known limitation: queryAccount subtracts every recorded payment (also external type O) from the deposits;
this is asserted as observed, not claimed as a correct general financial model.
Money types: A deposit, D drawback; payment types: P internal, O external, E difference.
"""
import uuid
from decimal import Decimal

from client import api
from contract import validate_response
from fixtures import IP, Person, tag

S = "inside-payment"


# --- Test data helpers -----------------------------------------------------------------

def balance(mongo, user_id):
    """Independent balance from the database: deposits (addMoney) minus recorded payments."""
    money = sum(Decimal(d["money"]) for d in mongo(S).addMoney.find({"userId": user_id}))
    spent = sum(Decimal(d["price"]) for d in mongo(S).payment.find({"userId": user_id}))
    return money - spent


def inside_payments(mongo, user_id):
    return [(d["orderId"], d["price"], d.get("type")) for d in mongo(S).payment.find({"userId": user_id})]


def deposits(mongo, user_id):
    return [(d["money"], d.get("type")) for d in mongo(S).addMoney.find({"userId": user_id})]


def order_status(mongo, order_id):
    return mongo("order").orders.find_one({"_id": uuid.UUID(order_id)})["status"]


# --- POST /inside_payment (pay an order) -----------------------------------------------------

# Pay an unpaid order whose price exactly equals the wallet balance (boundary).
# Expect an internal payment (type P), the order paid and a remaining balance of 0.
def test_ipy_01_a(mongo, request):
    person = Person(request, mongo, tag("IPY-01-A"), contact=False)
    person.wallet(100)
    order = person.order("order", "G1234", status=0, price="100.0")

    # Balance exactly equals the price (boundary); the supplied price is ignored.
    response = api(S, "POST", IP, {"userId": person.id, "orderId": order["id"], "tripId": "G1234", "price": "1.0"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert inside_payments(mongo, person.id) == [(order["id"], "100.0", "P")]
    assert order_status(mongo, order["id"]) == 1
    assert balance(mongo, person.id) == Decimal("0")


# Pay an unpaid order with insufficient wallet balance (minimal request).
# Expect a simulated external payment (type O) recorded in both services
# and the order paid.
def test_ipy_01_c(mongo, request):
    person = Person(request, mongo, tag("IPY-01-C"), contact=False)
    person.wallet(10)
    order = person.order("order", "G1234", status=0, price="100.0")
    request.addfinalizer(lambda: mongo("payment").payment.delete_many({"orderId": order["id"]}))

    # Insufficient balance: simulated external payment (type O); price omitted.
    response = api(S, "POST", IP, {"userId": person.id, "orderId": order["id"], "tripId": "G1234"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    external = [(d["userId"], d["price"]) for d in mongo("payment").payment.find({"orderId": order["id"]})]
    assert external == [(person.id, "100.0")]
    assert inside_payments(mongo, person.id) == [(order["id"], "100.0", "O")]
    assert order_status(mongo, order["id"]) == 1


# Pay an order whose UUID does not exist.
# Expect status 0 and no payment recorded.
def test_ipy_01_e(mongo, request):
    person = Person(request, mongo, tag("IPY-01-E"), contact=False)
    person.wallet(100)

    response = api(S, "POST", IP, {"userId": person.id, "orderId": str(uuid.uuid4()), "tripId": "G1234"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert inside_payments(mongo, person.id) == []


# Pay an order that has already been paid.
# Expect a rejection with still one payment and an unchanged balance.
def test_ipy_01_f(mongo, request):
    person = Person(request, mongo, tag("IPY-01-F"), contact=False)
    person.wallet(100)
    order = person.order("order", "G1234", status=0, price="100.0")
    setup = api(S, "POST", IP, {"userId": person.id, "orderId": order["id"], "tripId": "G1234"})
    assert setup.json()["status"] == 1, setup.text
    before = balance(mongo, person.id)

    # The order is already paid.
    response = api(S, "POST", IP, {"userId": person.id, "orderId": order["id"], "tripId": "G1234"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(inside_payments(mongo, person.id)) == 1
    assert balance(mongo, person.id) == before


# Pay without the required orderId.
# Expect a documented HTTP 400 naming orderId and no payment recorded.
def test_ipy_01_g(mongo, request):
    person = Person(request, mongo, tag("IPY-01-G"), contact=False)
    person.wallet(100)

    response = api(S, "POST", IP, {"userId": person.id, "tripId": "G1234"})

    assert response.status_code == 400
    validate_response(S, response)
    assert "orderId" in [e.get("field") for e in response.json().get("errors") or []]
    assert inside_payments(mongo, person.id) == []


# --- GET /inside_payment/{userId}/{money} (add money) ----------------------------------------

# Add money to an own wallet.
# Expect a new type-A deposit and the balance increased to 350.
def test_ipy_02_a(mongo, request):
    person = Person(request, mongo, tag("IPY-02-A"), contact=False)
    person.wallet(100)

    response = api(S, "GET", f"{IP}/{person.id}/250")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sorted(deposits(mongo, person.id)) == [("100", "A"), ("250", "A")]
    assert balance(mongo, person.id) == Decimal("350")


# --- GET /inside_payment/payment ----------------------------------------------------------------

# List all inside payments.
# Verify that an own difference payment is returned with price 12.5 and type E.
def test_ipy_03_a(mongo, request):
    person = Person(request, mongo, tag("IPY-03-A"), contact=False)
    person.wallet(100)
    order_id = str(uuid.uuid4())
    setup = api(S, "POST", IP + "/difference", {"userId": person.id, "orderId": order_id, "tripId": "G1234",
                                                "price": "12.5"})
    assert setup.json()["status"] == 1, setup.text

    response = api(S, "GET", IP + "/payment")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    mine = [(x.get("userId"), x.get("price"), x.get("type"))
            for x in response.json()["data"] if x.get("orderId") == order_id]
    assert mine == [(person.id, "12.5", "E")]


# --- GET /inside_payment/money ------------------------------------------------------------------

# List deposits through the documented Response<Void> operation (contract-only).
# Expect status 1 with null data when deposits exist.
def test_ipy_04_a():
    # Contract-only scenario: documented Response<Void>; no business payload exists.
    response = api(S, "GET", IP + "/money")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert response.json()["data"] is None


# --- GET /inside_payment/drawback/{userId}/{money} --------------------------------------------

# Draw back money to an own wallet.
# Expect a type-D refund record and the balance increased to 140.
def test_ipy_05_a(mongo, request):
    person = Person(request, mongo, tag("IPY-05-A"), contact=False)
    person.wallet(100)

    response = api(S, "GET", f"{IP}/drawback/{person.id}/40")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert sorted(deposits(mongo, person.id)) == [("100", "A"), ("40", "D")]
    assert balance(mongo, person.id) == Decimal("140")


# --- POST /inside_payment/difference ------------------------------------------------------------

# Pay a price difference from an own wallet.
# Expect a type-E payment and the balance reduced to 70.
def test_ipy_06_a(mongo, request):
    person = Person(request, mongo, tag("IPY-06-A"), contact=False)
    person.wallet(100)
    order_id = str(uuid.uuid4())

    response = api(S, "POST", IP + "/difference", {"userId": person.id, "orderId": order_id, "tripId": "G1234",
                                                   "price": "30"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert inside_payments(mongo, person.id) == [(order_id, "30", "E")]
    assert balance(mongo, person.id) == Decimal("70")


# Pay a price difference without the unused tripId.
# Expect a type-E payment for the order.
def test_ipy_06_b(mongo, request):
    person = Person(request, mongo, tag("IPY-06-B"), contact=False)
    person.wallet(100)
    order_id = str(uuid.uuid4())

    # tripId is not used by payDifference().
    response = api(S, "POST", IP + "/difference", {"userId": person.id, "orderId": order_id, "price": "30"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert inside_payments(mongo, person.id) == [(order_id, "30", "E")]


# Pay a price difference without the required price.
# Expect a documented HTTP 400 naming price and no payment.
def test_ipy_06_g(mongo, request):
    person = Person(request, mongo, tag("IPY-06-G"), contact=False)
    person.wallet(100)

    response = api(S, "POST", IP + "/difference", {"userId": person.id, "orderId": str(uuid.uuid4()),
                                                   "tripId": "G1234"})

    assert response.status_code == 400
    validate_response(S, response)
    assert "price" in [e.get("field") for e in response.json().get("errors") or []]
    assert inside_payments(mongo, person.id) == []


# --- GET /inside_payment/account ----------------------------------------------------------------

# List account balances after deposits and a difference payment.
# Expect the own balance 500 + 250 - 100 = 650 (compared numerically).
def test_ipy_07_a(mongo, request):
    person = Person(request, mongo, tag("IPY-07-A"), contact=False)
    person.wallet(500)
    deposit = api(S, "GET", f"{IP}/{person.id}/250")
    assert deposit.json()["status"] == 1, deposit.text
    difference = api(S, "POST", IP + "/difference", {"userId": person.id, "orderId": str(uuid.uuid4()),
                                                     "price": "100"})
    assert difference.json()["status"] == 1, difference.text

    response = api(S, "GET", IP + "/account")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # 500 + 250 - 100, compared numerically.
    mine = [Decimal(b["balance"]) for b in response.json()["data"] if b.get("userId") == person.id]
    assert mine == [Decimal("650")]


# --- POST /inside_payment/account ---------------------------------------------------------------

# Create a wallet account for a new user with an initial deposit.
# Expect one type-A deposit of 75.
def test_ipy_08_a(mongo, request):
    person = Person(request, mongo, tag("IPY-08-A"), contact=False)

    response = api(S, "POST", IP + "/account", {"userId": person.id, "money": "75"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert deposits(mongo, person.id) == [("75", "A")]


# Create a wallet account for a user who already has one.
# Expect status 0 and the original deposit unchanged.
def test_ipy_08_c(mongo, request):
    person = Person(request, mongo, tag("IPY-08-C"), contact=False)
    person.wallet(75)

    response = api(S, "POST", IP + "/account", {"userId": person.id, "money": "500"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert [money for money, _ in deposits(mongo, person.id)] == ["75"]
