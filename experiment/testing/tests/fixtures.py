"""Shared helpers of the regression tests: fixture data, cleanup and Mailpit access.

Every fixture registers its cleanup with request.addfinalizer() before it creates data.
Finalizers run in reverse order of registration, also when the test fails.
"""
import datetime as dt
import random
import time
import uuid

import requests
from bson.codec_options import CodecOptions
from bson.raw_bson import RawBSONDocument

from client import api

ST = "/api/v1/stationservice/stations"
TRN = "/api/v1/trainservice/trains"
RT = "/api/v1/routeservice/routes"
PR = "/api/v1/priceservice/prices"
TR = "/api/v1/travelservice"
CON = "/api/v1/contactservice/contacts"
IP = "/api/v1/inside_pay_service/inside_payment"
O = {"order": "/api/v1/orderservice/order", "order-other": "/api/v1/orderOtherService/orderOther"}

MAILPIT = "http://mailpit:8025"

SERVICE_TZ = dt.timezone(dt.timedelta(hours=8))   # Java default zone of the services (Asia/Shanghai)
TRAVEL_DAY = dt.datetime(2030, 1, 15, tzinfo=dt.timezone.utc)
TRAVEL_MS = int(TRAVEL_DAY.timestamp() * 1000)    # 2030-01-15T00:00:00Z
TRIP_START_MS = TRAVEL_MS + 3600 * 1000           # 2030-01-15T01:00:00Z
PROPORTION = 0.5                                   # seed DirectTicketAllocationProportion


def tag(test_id):
    """Unique fixture prefix of one test execution, e.g. t4sta02a1b2c3d."""
    return "t4" + test_id.replace("-", "").lower() + uuid.uuid4().hex[:6]


def _created(response):
    """Precondition of a fixture creation call: Response.status 1. Returns $.data."""
    assert response.json()["status"] == 1, \
        f"fixture creation failed: HTTP {response.status_code}: {response.text[:300]}"
    return response.json()["data"]


# --- Dates -------------------------------------------------------------------

def ms(d):
    return int(d.timestamp() * 1000)


def service_today_noon(offset_days=0):
    """Noon of (service-local today + offset_days) as epoch ms."""
    now = dt.datetime.now(SERVICE_TZ)
    noon = dt.datetime(now.year, now.month, now.day, 12, tzinfo=SERVICE_TZ) + dt.timedelta(days=offset_days)
    return ms(noon)


def java_date(d):
    """java.util.Date#toString-compatible path value accepted by Date#parse (GMT)."""
    return d.astimezone(dt.timezone.utc).strftime("%a %b %d %H:%M:%S GMT %Y")


def trip_number(prefix="G"):
    return f"{prefix}{random.randint(10_000_000, 99_999_999)}"


# --- Reference data ------------------------------------------------------------

def own_trip_cleanup(request, mongo, trip_id):
    db = mongo("travel")
    request.addfinalizer(lambda: db.trip.delete_many({"_id.type": trip_id[0], "_id.number": trip_id[1:]}))


class Network:
    """Own stations x,y,z(,w), route x->y->z (0,120,300(,420)), train type (economy 11, confort 7,
    speed 60), price config (basic 0.35, first 1.25) and, optionally, a trip on 2030-01-15.

    ``prefix`` is the fixture tag of the network; a second network of the same test uses tag + "n2".
    """

    DIST3, DIST4 = [0, 120, 300], [0, 120, 300, 420]
    ECONOMY, CONFORT, SPEED = 11, 7, 60
    BASIC, FIRST = 0.35, 1.25

    def __init__(self, request, mongo, prefix, trip=True, trip_prefix="G", stations=3):
        self.request, self.mongo = request, mongo
        letters = "xyzw"[:stations]
        self.DIST = self.DIST3 if stations == 3 else self.DIST4
        self.ids = [f"{prefix}{ch}" for ch in letters]
        self.names = [f"{ch.upper()} {prefix}" for ch in letters]
        self.route_id = "t4-" + str(uuid.uuid4())
        self.train_type = f"{prefix}tt"
        self.price_id = str(uuid.uuid4())
        self.trip_id = trip_number(trip_prefix) if trip else None
        ids, rid, tt = list(self.ids), self.route_id, self.train_type
        request.addfinalizer(lambda: mongo("station").station.delete_many({"_id": {"$in": ids}}))
        request.addfinalizer(lambda: mongo("route").routes.delete_many({"_id": rid}))
        request.addfinalizer(lambda: mongo("train").trainType.delete_many({"_id": tt}))
        request.addfinalizer(lambda: mongo("price").price_config.delete_many({"routeId": rid}))
        for i, n in zip(self.ids, self.names):
            _created(api("station", "POST", ST, {"id": i, "name": n, "stayTime": 2}))
        _created(api("route", "POST", RT, {"id": rid, "startStation": ids[0], "endStation": ids[-1],
                                           "stationList": ",".join(ids),
                                           "distanceList": ",".join(str(d) for d in self.DIST)}))
        _created(api("train", "POST", TRN, {"id": tt, "economyClass": self.ECONOMY,
                                            "confortClass": self.CONFORT, "averageSpeed": self.SPEED}))
        _created(api("price", "POST", PR, {"id": self.price_id, "routeId": rid, "trainType": tt,
                                           "basicPriceRate": self.BASIC, "firstClassPriceRate": self.FIRST}))
        if trip:
            self.add_trip(self.trip_id)

    def trip_body(self, trip_id):
        return {"tripId": trip_id, "trainTypeId": self.train_type, "routeId": self.route_id,
                "startingStationId": self.ids[0], "stationsId": self.ids[1], "terminalStationId": self.ids[-1],
                "startingTime": TRIP_START_MS, "endTime": TRIP_START_MS + 300 * 60 * 1000}

    def add_trip(self, trip_id, create=True):
        own_trip_cleanup(self.request, self.mongo, trip_id)
        if create:
            _created(api("travel", "POST", TR + "/trips", self.trip_body(trip_id)))
        return self.trip_body(trip_id)


# --- Orders ----------------------------------------------------------------------

def order_body(account, train, **over):
    order = {"boughtDate": ms(dt.datetime.now(dt.timezone.utc)), "travelDate": TRAVEL_MS,
             "travelTime": TRIP_START_MS, "accountId": account, "contactsName": "TCL4 Passenger",
             "documentType": 1, "contactsDocumentNumber": "TCL4DOC", "trainNumber": train, "coachNumber": 5,
             "seatClass": 3, "seatNumber": "1", "from": "shanghai", "to": "nanjing", "status": 0,
             "price": "100.0"}
    order.update(over)
    return order


def account_orders_cleanup(request, mongo, service, account):
    account_uuid = uuid.UUID(account)
    request.addfinalizer(lambda: mongo(service).orders.delete_many({"accountId": account_uuid}))


def add_order(request, mongo, service, account, train, **over):
    """Setup order through the admin create API (cleanup by fixture account). Returns (data, body)."""
    account_orders_cleanup(request, mongo, service, account)
    order = order_body(account, train, **over)
    response = api(service, "POST", O[service] + "/admin", order)
    return _created(response), order


# --- Accounts --------------------------------------------------------------------

class Person:
    """Fixture account: user record inserted directly (registration is excluded), optional contact,
    and one cleanup removing every record keyed by the account (orders of both order services and their
    assurances, contacts, inside-payment/payment records, user) and the account's mail."""

    def __init__(self, request, mongo, prefix, contact=True):
        self.prefix = prefix
        self.uid = uuid.uuid4()
        self.id = str(self.uid)
        self.name = prefix + "user"
        self.email = f"{self.name}@tcl4.invalid"
        uid, account, email = self.uid, self.id, self.email

        def purge():
            for service in ("order", "order-other"):
                ids = [d["_id"] for d in mongo(service).orders.find({"accountId": uid}, {"_id": 1})]
                if ids:
                    mongo("assurance").assurance.delete_many({"orderId": {"$in": ids}})
                mongo(service).orders.delete_many({"accountId": uid})
            mongo("contacts").contacts.delete_many({"accountId": uid})
            for service in ("inside-payment", "payment"):
                mongo(service).payment.delete_many({"userId": account})
                mongo(service).addMoney.delete_many({"userId": account})
            mongo("user").user.delete_many({"userId": uid})
            delete_mail(email)

        request.addfinalizer(purge)
        mongo("user").user.insert_one({"_class": "user.entity.User", "userId": uid, "userName": self.name,
                                       "password": "tcl4-fixture", "gender": 1, "documentType": 1,
                                       "documentNum": prefix.upper(), "email": self.email})
        self.contact = None
        if contact:
            response = api("contacts", "POST", CON, {"accountId": account, "name": f"Passenger {prefix}",
                                                     "documentType": 1, "documentNumber": f"DOC{prefix}",
                                                     "phoneNumber": "0123456789"})
            self.contact = _created(response)

    def wallet(self, money):
        _created(api("inside-payment", "POST", IP + "/account", {"userId": self.id, "money": str(money)}))

    def order(self, service, train, **over):
        order = order_body(self.id, train, contactsName=f"Passenger {self.prefix}", **over)
        response = api(service, "POST", O[service] + "/admin", order)
        return _created(response)


def security_limits(request, mongo, hour=None, valid=None):
    """Temporarily lower the shared security thresholds; the original raw documents are restored."""
    raw = mongo("security").get_collection(
        "security_config", codec_options=CodecOptions(document_class=RawBSONDocument))
    originals = [raw.find_one({"name": n}) for n in ("max_order_1_hour", "max_order_not_use")]

    def restore():
        for doc in originals:
            raw.replace_one({"_id": doc["_id"]}, doc)

    request.addfinalizer(restore)
    col = mongo("security").security_config
    if hour is not None:
        col.update_one({"name": "max_order_1_hour"}, {"$set": {"value": str(hour)}})
    if valid is not None:
        col.update_one({"name": "max_order_not_use"}, {"$set": {"value": str(valid)}})


# --- Mailpit ---------------------------------------------------------------------

def mail_messages():
    r = requests.get(f"{MAILPIT}/api/v1/messages", params={"limit": 2000}, timeout=20)
    r.raise_for_status()
    return r.json().get("messages") or []


def mail_to(address):
    return [m for m in mail_messages() if address in [t.get("Address") for t in m.get("To") or []]]


def mail_text(message_id):
    r = requests.get(f"{MAILPIT}/api/v1/message/{message_id}", timeout=20)
    r.raise_for_status()
    j = r.json()
    return (j.get("Text") or "") + "\n" + (j.get("HTML") or "")


def delete_mail(address):
    ids = [m["ID"] for m in mail_to(address)]
    if ids:
        requests.delete(f"{MAILPIT}/api/v1/messages", json={"IDs": ids}, timeout=20).raise_for_status()
    return len(ids)


def wait_mail(address, count=1, timeout=20.0):
    """Bounded polling for asynchronous SMTP delivery: returns as soon as ``count`` messages are present."""
    end = time.time() + timeout
    found = []
    while time.time() < end:
        found = mail_to(address)
        if len(found) >= count:
            return found
        time.sleep(0.3)
    return found
