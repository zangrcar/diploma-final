"""Notification service: 12 regression scenarios (NOT-0x-D are additional scenarios approved on 2026-12-15).

Templates: preserve_success (no orderNumber), order_create/changed (no price), order_cancel (username, price only).
Mail delivery is asynchronous and verified through Mailpit with bounded polling.
"""
import time

from client import api
from contract import validate_response
from fixtures import delete_mail, mail_messages, mail_text, tag, wait_mail

S = "notification"
NO = "/api/v1/notifyservice/notification"


# --- Test data and Mailpit helpers -------------------------------------------------------

def mailbox(request, test_id):
    """Unique recipient address; its mail is deleted after the test."""
    email = tag(test_id) + "@tcl4.invalid"
    request.addfinalizer(lambda: delete_mail(email))
    return email


def notify_info(email, **over):
    info = {"email": email, "orderNumber": "ORD-" + email[:12], "username": "TCL4 User",
            "startingPlace": "Shang Hai", "endPlace": "Nan Jing", "startingTime": "09:00", "date": "2030-01-15",
            "seatClass": "FirstClassSeat", "seatNumber": "17", "price": "122.5"}
    info.update(over)
    return info


def received(email):
    """Wait for the asynchronous mail; returns (subjects, text of the first message)."""
    mails = wait_mail(email, 1)
    text = mail_text(mails[0]["ID"]) if mails else ""
    return [m.get("Subject") for m in mails], text


def malformed_recipient(request, test_id):
    """Syntactically malformed recipient: an unbalanced angle bracket ('<local@tcl4.invalid', missing '>').
    It is rejected by the JavaMail address parser before any SMTP interaction."""
    good = tag(test_id) + "@tcl4.invalid"
    request.addfinalizer(lambda: delete_mail(good))   # defensive cleanup of the well-formed variant
    return "<" + good


def new_mail_subjects(before, window=4.0):
    """Subjects of Mailpit messages not in ``before``, polled for a bounded window (expected none)."""
    deadline = time.time() + window
    new = []
    while time.time() < deadline and not new:
        new = [m.get("Subject") for m in mail_messages() if m["ID"] not in before]
        time.sleep(0.3)
    return new


# --- POST /notification/preserve_success ----------------------------------------------------

# Send a preserve-success notification with all NotifyInfo properties.
# Expect true and one "Preserve Success" mail containing the relation and price.
def test_not_01_a(request):
    info = notify_info(mailbox(request, "NOT-01-A"))

    response = api(S, "POST", NO + "/preserve_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Preserve Success"]
    assert ("Shang Hai" in text, "Nan Jing" in text, "122.5" in text) == (True, True, True)


# Send a preserve-success notification without the unused orderNumber.
# Expect true and one "Preserve Success" mail containing the relation and price.
def test_not_01_b(request):
    info = notify_info(mailbox(request, "NOT-01-B"))
    info.pop("orderNumber")   # not used by the template

    response = api(S, "POST", NO + "/preserve_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Preserve Success"]
    assert ("Nan Jing" in text, "122.5" in text) == (True, True)


# Send a preserve-success notification to a malformed recipient address.
# Expect false and no new mail in Mailpit.
def test_not_01_d(request):
    before = {m["ID"] for m in mail_messages()}   # Mailpit reachable; current content recorded
    info = notify_info(malformed_recipient(request, "NOT-01-D"))   # only the recipient is malformed

    response = api(S, "POST", NO + "/preserve_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is False
    assert new_mail_subjects(before) == []


# --- POST /notification/order_create_success ------------------------------------------------

# Send an order-create notification with all properties.
# Expect true and one "Order Create Success" mail containing the order number.
def test_not_02_a(request):
    info = notify_info(mailbox(request, "NOT-02-A"))

    response = api(S, "POST", NO + "/order_create_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Order Create Success"]
    assert info["orderNumber"] in text


# Send an order-create notification without the unused price.
# Expect true and one "Order Create Success" mail containing the order number.
def test_not_02_b(request):
    info = notify_info(mailbox(request, "NOT-02-B"))
    info.pop("price")   # not used by the template

    response = api(S, "POST", NO + "/order_create_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Order Create Success"]
    assert info["orderNumber"] in text


# Send an order-create notification to a malformed recipient address.
# Expect false and no new mail in Mailpit.
def test_not_02_d(request):
    before = {m["ID"] for m in mail_messages()}
    info = notify_info(malformed_recipient(request, "NOT-02-D"))

    response = api(S, "POST", NO + "/order_create_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is False
    assert new_mail_subjects(before) == []


# --- POST /notification/order_changed_success -----------------------------------------------

# Send an order-changed notification with all properties.
# Expect true and one "Order Changed Success" mail containing the order number.
def test_not_03_a(request):
    info = notify_info(mailbox(request, "NOT-03-A"))

    response = api(S, "POST", NO + "/order_changed_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Order Changed Success"]
    assert info["orderNumber"] in text


# Send an order-changed notification without the unused price.
# Expect true and one "Order Changed Success" mail containing the order number.
def test_not_03_b(request):
    info = notify_info(mailbox(request, "NOT-03-B"))
    info.pop("price")   # not used by the template

    response = api(S, "POST", NO + "/order_changed_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Order Changed Success"]
    assert info["orderNumber"] in text


# Send an order-changed notification to a malformed recipient address.
# Expect false and no new mail in Mailpit.
def test_not_03_d(request):
    before = {m["ID"] for m in mail_messages()}
    info = notify_info(malformed_recipient(request, "NOT-03-D"))

    response = api(S, "POST", NO + "/order_changed_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is False
    assert new_mail_subjects(before) == []


# --- POST /notification/order_cancel_success ------------------------------------------------

# Send an order-cancel notification with all properties.
# Expect true and one "Order Cancel Success" mail containing the price.
def test_not_04_a(request):
    info = notify_info(mailbox(request, "NOT-04-A"))

    response = api(S, "POST", NO + "/order_cancel_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(info["email"])
    assert subjects == ["Order Cancel Success"]
    assert "122.5" in text


# Send an order-cancel notification with only email, username and price.
# Expect true and one "Order Cancel Success" mail containing username and price.
def test_not_04_b(request):
    email = mailbox(request, "NOT-04-B")
    # Only the data used by the template.
    info = {"email": email, "username": "TCL4 User", "price": "122.5"}

    response = api(S, "POST", NO + "/order_cancel_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is True
    subjects, text = received(email)
    assert subjects == ["Order Cancel Success"]
    assert ("TCL4 User" in text, "122.5" in text) == (True, True)


# Send an order-cancel notification to a malformed recipient address.
# Expect false and no new mail in Mailpit.
def test_not_04_d(request):
    before = {m["ID"] for m in mail_messages()}
    info = notify_info(malformed_recipient(request, "NOT-04-D"))

    response = api(S, "POST", NO + "/order_cancel_success", info)

    assert response.status_code == 200
    validate_response(S, response)
    assert response.json() is False
    assert new_mail_subjects(before) == []
