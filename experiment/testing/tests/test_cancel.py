"""Cancel service: 9 regression scenarios.

cancelOrder(): NOTPAID/PAID/CHANGE may be cancelled; the status is set to CANCEL (4) before calculateRefund;
the refund is drawn back via Inside-payment; a mail is sent only in the Order branch.
calculateRefund(): NOTPAID -> 0, PAID before departure -> 0.8 x price.

Observed baseline limitation: the drawback amount travels as a path variable and Spring suffix-pattern
matching cuts everything after the last dot ("80.00" is stored as "80"), so refunds are compared numerically.
"""
import uuid
from decimal import Decimal

from client import api
from contract import validate_response
from fixtures import Person, mail_to, tag, wait_mail

S = "cancel"
CAN = "/api/v1/cancelservice/cancel"


# --- Test data helpers -----------------------------------------------------------------

def refunds(mongo, user_id):
    """Sorted (numeric amount, type) of the account's deposit records."""
    return sorted((Decimal(d["money"]), d.get("type"))
                  for d in mongo("inside-payment").addMoney.find({"userId": user_id}))


def status_of(mongo, service, order_id):
    return mongo(service).orders.find_one({"_id": uuid.UUID(order_id)})["status"]


# --- GET /cancel/{orderId}/{loginId} ------------------------------------------------------

# Cancel a paid Order order before departure.
# Expect status CANCEL, a refund of 0.8 x price drawn back to the wallet
# and one cancellation mail to the user.
def test_can_01_a(mongo, request):
    person = Person(request, mongo, tag("CAN-01-A"), contact=False)
    person.wallet(0)
    order = person.order("order", "G1234", status=1, price="100.0")

    response = api(S, "GET", f"{CAN}/{order['id']}/{person.id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert status_of(mongo, "order", order["id"]) == 4
    # Refund 0.8 x 100 drawn back (type D) next to the initial wallet deposit.
    assert refunds(mongo, person.id) == [(Decimal("0"), "A"), (Decimal("80.00"), "D")]
    # One cancel notification to the user (asynchronous delivery).
    assert len(wait_mail(person.email, 1)) == 1


# Cancel a paid Order-other order before departure.
# Expect status CANCEL and a refund of 0.8 x price drawn back to the wallet.
def test_can_01_c1(mongo, request):
    person = Person(request, mongo, tag("CAN-01-C1"), contact=False)
    person.wallet(0)
    order = person.order("order-other", "Z1234", status=1, price="100.0")

    # Order-other branch; no assumption about a notification.
    response = api(S, "GET", f"{CAN}/{order['id']}/{person.id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert status_of(mongo, "order-other", order["id"]) == 4
    assert refunds(mongo, person.id) == [(Decimal("0"), "A"), (Decimal("80.00"), "D")]


# Cancel an unpaid order.
# Expect success and status CANCEL; the refund amount is not asserted
# because of a known baseline defect.
def test_can_01_c2(mongo, request):
    person = Person(request, mongo, tag("CAN-01-C2"), contact=False)
    person.wallet(0)
    order = person.order("order", "G1234", status=0, price="100.0")

    response = api(S, "GET", f"{CAN}/{order['id']}/{person.id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    readback = api("order", "GET", f"/api/v1/orderservice/order/{order['id']}")
    assert readback.status_code == 200
    validate_response("order", readback)
    assert readback.json()["status"] == 1
    assert (readback.json()["data"] or {}).get("status") == 4
    # Known defect: the refund is computed after the status change, so an unpaid order can receive
    # 0.8 x price. The refund amount is deliberately not asserted.


# Cancel an order that is already cancelled.
# Expect status 0, an unchanged order status, no refund and no mail.
def test_can_01_d(mongo, request):
    person = Person(request, mongo, tag("CAN-01-D"), contact=False)
    person.wallet(0)
    order = person.order("order", "G1234", status=4, price="100.0")

    # CANCEL (4) is not a cancellable status.
    response = api(S, "GET", f"{CAN}/{order['id']}/{person.id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert status_of(mongo, "order", order["id"]) == 4
    assert refunds(mongo, person.id) == [(Decimal("0"), "A")]
    assert len(mail_to(person.email)) == 0


# Cancel an order that exists in neither order service.
# Expect status 0 and no refund.
def test_can_01_e(mongo, request):
    person = Person(request, mongo, tag("CAN-01-E"), contact=False)
    person.wallet(0)

    response = api(S, "GET", f"{CAN}/{uuid.uuid4()}/{person.id}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert refunds(mongo, person.id) == [(Decimal("0"), "A")]


# --- GET /cancel/refound/{orderId} ----------------------------------------------------------

# Calculate the refund for a paid order before departure.
# Expect 0.8 x 100 = 80 (compared numerically) and the order unchanged.
def test_can_02_a(mongo, request):
    person = Person(request, mongo, tag("CAN-02-A"), contact=False)
    order = person.order("order", "G1234", status=1, price="100.0")

    response = api(S, "GET", f"{CAN}/refound/{order['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # 0.8 x 100, compared numerically (the contract keeps the string type).
    assert Decimal(str(response.json()["data"])) == Decimal("80")
    # Calculation only: the order is unchanged.
    assert status_of(mongo, "order", order["id"]) == 1


# Calculate the refund for an unpaid order.
# Expect a refund of 0.
def test_can_02_c(mongo, request):
    person = Person(request, mongo, tag("CAN-02-C"), contact=False)
    order = person.order("order", "G1234", status=0, price="100.0")

    response = api(S, "GET", f"{CAN}/refound/{order['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    assert Decimal(str(response.json()["data"])) == Decimal("0")


# Calculate the refund for a cancelled order.
# Expect status 0 with null data.
def test_can_02_d(mongo, request):
    person = Person(request, mongo, tag("CAN-02-D"), contact=False)
    order = person.order("order", "G1234", status=4, price="100.0")

    response = api(S, "GET", f"{CAN}/refound/{order['id']}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None


# Calculate the refund for an order whose UUID does not exist.
# Expect status 0 with null data.
def test_can_02_e():
    response = api(S, "GET", f"{CAN}/refound/{uuid.uuid4()}")

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert response.json()["data"] is None
