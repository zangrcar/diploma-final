"""Payment service (simulated external payment): 6 regression scenarios."""
import uuid

from client import api
from contract import validate_response

S = "payment"
PAY = "/api/v1/paymentservice/payment"


# --- Test data helpers -----------------------------------------------------------------

def new_user(request, mongo):
    """Fresh user id; its payment and addMoney records are deleted after the test."""
    user_id = str(uuid.uuid4())
    request.addfinalizer(lambda: mongo("payment").payment.delete_many({"userId": user_id}))
    request.addfinalizer(lambda: mongo("payment").addMoney.delete_many({"userId": user_id}))
    return user_id


def payments_of_order(mongo, order_id):
    return list(mongo("payment").payment.find({"orderId": order_id}))


# --- GET /payment ------------------------------------------------------------------------

# List all external payment records.
# Verify that an own payment created in setup is returned with its user and price.
def test_pay_01_a(mongo, request):
    user_id, order_id = new_user(request, mongo), str(uuid.uuid4())
    setup = api(S, "POST", PAY, {"orderId": order_id, "userId": user_id, "price": "88.5"})
    assert setup.json()["status"] == 1, setup.text

    response = api(S, "GET", PAY)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    mine = [(p.get("userId"), p.get("price")) for p in response.json()["data"] if p.get("orderId") == order_id]
    assert mine == [(user_id, "88.5")]


# --- POST /payment -------------------------------------------------------------------------

# Record an external payment for a new order with a client-supplied ID.
# Expect one stored record with user and price and a generated ID.
def test_pay_02_a(mongo, request):
    user_id, order_id, sent = new_user(request, mongo), str(uuid.uuid4()), str(uuid.uuid4())

    response = api(S, "POST", PAY, {"id": sent, "orderId": order_id, "userId": user_id, "price": "120.0"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # One record for the order; the supplied id is ignored (generated id).
    assert [(d["userId"], d["price"], d["_id"] != sent) for d in payments_of_order(mongo, order_id)] == \
        [(user_id, "120.0", True)]


# Record an external payment without an ID.
# Expect one stored record for the order.
def test_pay_02_b(mongo, request):
    user_id, order_id = new_user(request, mongo), str(uuid.uuid4())

    response = api(S, "POST", PAY, {"orderId": order_id, "userId": user_id, "price": "64.0"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert [(d["userId"], d["price"]) for d in payments_of_order(mongo, order_id)] == [(user_id, "64.0")]


# Record a second external payment for the same order.
# Expect a rejection (status 0) and still one record.
def test_pay_02_f(mongo, request):
    user_id, order_id = new_user(request, mongo), str(uuid.uuid4())
    setup = api(S, "POST", PAY, {"orderId": order_id, "userId": user_id, "price": "64.0"})
    assert setup.json()["status"] == 1, setup.text

    # Repeated payment for the same orderId.
    response = api(S, "POST", PAY, {"orderId": order_id, "userId": user_id, "price": "64.0"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(payments_of_order(mongo, order_id)) == 1


# --- POST /payment/money -------------------------------------------------------------------

# Record a deposit from a full Payment body.
# Expect the returned money equal to the price and one stored addMoney record.
def test_pay_03_a(mongo, request):
    user_id = new_user(request, mongo)

    response = api(S, "POST", PAY + "/money", {"id": str(uuid.uuid4()), "orderId": str(uuid.uuid4()),
                                               "userId": user_id, "price": "300.0"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("userId"), data.get("money")) == (user_id, "300.0")
    assert [d.get("money") for d in mongo("payment").addMoney.find({"userId": user_id})] == ["300.0"]


# Record a deposit with only userId and price.
# Expect the returned money equal to the price and one stored addMoney record.
def test_pay_03_b(mongo, request):
    user_id = new_user(request, mongo)

    response = api(S, "POST", PAY + "/money", {"userId": user_id, "price": "45.5"})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    data = response.json()["data"]
    assert (data.get("userId"), data.get("money")) == (user_id, "45.5")
    assert [d.get("money") for d in mongo("payment").addMoney.find({"userId": user_id})] == ["45.5"]
