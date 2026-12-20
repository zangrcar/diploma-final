import requests
import jwt
from datetime import datetime, timezone, timedelta

PORTS = {
    "station": 12345,
    "train": 14567,
    "route": 11178,
    "price": 16579,
    "config": 15679,
    "order": 12031,
    "order-other": 12032,
    "seat": 18898,
    "basic": 15680,
    "ticketinfo": 15681,
    "travel": 12346,
    "preserve": 14568,
    "security": 11188,
    "contacts": 12347,
    "user": 12342,
    "notification": 17853,
    "inside-payment": 18673,
    "payment": 19001,
    "cancel": 18885,
    "assurance": 18888,
}

client = requests.Session()
token = jwt.encode(
    {
        "sub": "test_suite",
        "roles": ["ROLE_USER", "ROLE_ADMIN"],
        "exp": datetime.now(timezone.utc) + timedelta(hours=12),
    },
    "secret",
    algorithm="HS256",
)

client.headers["Authorization"] = f"Bearer {token}"

def api(service, method, path, body=None, params=None, headers=None):
    url = f"http://ts-{service}-service:{PORTS[service]}{path}"

    return client.request(
        method,
        url,
        json=body,
        params=params,
        headers=headers,
        timeout=60,
        allow_redirects=False,
    )