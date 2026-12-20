"""Preserve service: 5 regression scenarios.

preserve(): security check -> contacts -> trip detail -> seat -> order -> assurance -> mail.
Food and consign properties are sent with neutral values (foodType 0, consigneeName empty) so that the
excluded Food/Consign services are not called; their business effect is not asserted.
"""
import datetime as dt
import uuid
from decimal import Decimal

from client import api
from contract import validate_response
from fixtures import TRAVEL_MS, Network, Person, mail_text, mail_to, ms, security_limits, tag, wait_mail

S = "preserve"
PRS = "/api/v1/preserveservice/preserve"
NEUTRAL = {"foodType": 0, "stationName": "", "storeName": "", "foodName": "", "foodPrice": 0.0,
           "handleDate": "", "consigneeName": "", "consigneePhone": "", "consigneeWeight": 0.0, "within": False}


# --- Test data helpers -----------------------------------------------------------------

def reservation(person, net):
    """Business-valid minimal reservation of the whole own trip X -> Z."""
    return {"accountId": person.id, "contactsId": person.contact["id"], "tripId": net.trip_id, "date": TRAVEL_MS,
            "from": net.names[0], "to": net.names[-1]}


def orders_of(mongo, person):
    return list(mongo("order").orders.find({"accountId": person.uid}))


def summary(order):
    """Essential stored order information (travelDate as epoch milliseconds)."""
    return {"accountId": str(order["accountId"]), "trainNumber": order["trainNumber"], "status": order["status"],
            "seatClass": order["seatClass"], "from": order["from"], "to": order["to"],
            "contactsName": order["contactsName"], "contactsDocumentNumber": order.get("contactsDocumentNumber"),
            "travelDate": int(order["travelDate"].replace(tzinfo=dt.timezone.utc).timestamp() * 1000)}


def expected_order(person, net, seat_class):
    return {"accountId": person.id, "trainNumber": net.trip_id, "status": 0, "seatClass": seat_class,
            "from": net.ids[0], "to": net.ids[-1], "contactsName": person.contact["name"],
            "contactsDocumentNumber": person.contact["documentNumber"], "travelDate": TRAVEL_MS}


# --- Tests -------------------------------------------------------------------------------

# Reserve a first-class ticket with assurance on an own trip.
# Expect one unpaid first-class order with the correct price and seat,
# one TRAFFIC_ACCIDENT assurance and a "Preserve Success" mail to the user.
def test_prs_01_a(mongo, request):
    t = tag("PRS-01-A")
    net = Network(request, mongo, t)
    person = Person(request, mongo, t)

    response = api(S, "POST", PRS, {**reservation(person, net), "seatType": 2, "assurance": 1, **NEUTRAL})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # One NOTPAID first-class order of the account.
    orders = orders_of(mongo, person)
    assert [summary(o) for o in orders] == [expected_order(person, net, 2)]
    # Price = distance 300 x first-class rate 1.25.
    price = Decimal(orders[0]["price"]) if orders else None
    assert price is not None and abs(price - Decimal(str(300 * Network.FIRST))) < Decimal("0.005"), price
    seat = int(orders[0]["seatNumber"]) if orders else -1
    assert 1 <= seat <= Network.CONFORT
    # One TRAFFIC_ACCIDENT assurance for the order.
    assurances = list(mongo("assurance").assurance.find({"orderId": orders[0]["_id"]})) if orders else []
    assert [a.get("type") for a in assurances] == ["TRAFFIC_ACCIDENT"]
    # One "Preserve Success" mail to the user mentioning the relation (asynchronous delivery).
    mails = wait_mail(person.email, 1)
    assert [(m["To"][0]["Address"], m.get("Subject")) for m in mails] == [(person.email, "Preserve Success")]
    text = mail_text(mails[0]["ID"]) if mails else ""
    assert (net.ids[0] in text, net.ids[-1] in text) == (True, True)


# Reserve a ticket with the minimal request (seatType and assurance omitted).
# Expect one unpaid second-class order with the correct price and seat, no assurance
# and a "Preserve Success" mail to the user.
def test_prs_01_c(mongo, request):
    t = tag("PRS-01-C")
    net = Network(request, mongo, t)
    person = Person(request, mongo, t)

    # seatType and assurance omitted: defaults 0 (second-class branch) and no assurance.
    response = api(S, "POST", PRS, reservation(person, net))

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 1
    # One NOTPAID second-class order of the account.
    orders = orders_of(mongo, person)
    assert [summary(o) for o in orders] == [expected_order(person, net, 3)]
    # Price = distance 300 x basic rate 0.35.
    price = Decimal(orders[0]["price"]) if orders else None
    assert price is not None and abs(price - Decimal(str(300 * Network.BASIC))) < Decimal("0.005"), price
    seat = int(orders[0]["seatNumber"]) if orders else -1
    assert 1 <= seat <= Network.ECONOMY
    # No assurance.
    assurances = list(mongo("assurance").assurance.find({"orderId": orders[0]["_id"]})) if orders else []
    assert [a.get("type") for a in assurances] == []
    # One "Preserve Success" mail to the user mentioning the relation.
    mails = wait_mail(person.email, 1)
    assert [(m["To"][0]["Address"], m.get("Subject")) for m in mails] == [(person.email, "Preserve Success")]
    text = mail_text(mails[0]["ID"]) if mails else ""
    assert (net.ids[0] in text, net.ids[-1] in text) == (True, True)


# Reserve a ticket for an account that already exceeds the lowered valid-order limit.
# Expect the security check to reject it: no new order, no assurance and no mail.
def test_prs_01_d(mongo, request):
    t = tag("PRS-01-D")
    net = Network(request, mongo, t)
    person = Person(request, mongo, t)
    # The account already holds 2 valid orders bought hours ago; the valid-order limit is lowered to 1.
    old = ms(dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=5))
    for seat in ("1", "2"):
        person.order("order", "G1234", status=0, seatNumber=seat, boughtDate=old)
    security_limits(request, mongo, valid=1)

    response = api(S, "POST", PRS, {**reservation(person, net), "seatType": 2, "assurance": 1, **NEUTRAL})

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    orders = orders_of(mongo, person)
    assert len(orders) == 2
    assert mongo("assurance").assurance.count_documents({"orderId": {"$in": [o["_id"] for o in orders]}}) == 0
    assert len(mail_to(person.email)) == 0


# Reserve a ticket with an unknown contactsId.
# Expect status 0 with no order and no mail.
def test_prs_01_e(mongo, request):
    t = tag("PRS-01-E")
    net = Network(request, mongo, t)
    person = Person(request, mongo, t, contact=False)
    reservation_body = {"accountId": person.id, "contactsId": str(uuid.uuid4()), "tripId": net.trip_id,
                        "date": TRAVEL_MS, "from": net.names[0], "to": net.names[-1], "seatType": 2,
                        "assurance": 1, **NEUTRAL}

    response = api(S, "POST", PRS, reservation_body)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json()["status"] == 0
    assert len(orders_of(mongo, person)) == 0
    assert len(mail_to(person.email)) == 0


# Reserve a ticket without the required contactsId.
# Expect a documented HTTP 400 naming contactsId and no order.
def test_prs_01_f(mongo, request):
    t = tag("PRS-01-F")
    net = Network(request, mongo, t)
    person = Person(request, mongo, t, contact=False)
    reservation_body = {"accountId": person.id, "tripId": net.trip_id, "date": TRAVEL_MS, "from": net.names[0],
                        "to": net.names[-1], "seatType": 2, "assurance": 1}

    response = api(S, "POST", PRS, reservation_body)

    assert response.status_code == 400
    validate_response(S, response)
    assert "contactsId" in [e.get("field") for e in response.json().get("errors") or []]
    assert len(orders_of(mongo, person)) == 0
