import pytest
from pymongo import MongoClient


@pytest.fixture(scope="session")
def mongo():
    clients = {}

    def database(service):
        if service not in clients:
            clients[service] = MongoClient(
                f"mongodb://ts-{service}-mongo:27017",
                uuidRepresentation="javaLegacy",
                serverSelectionTimeoutMS=8000,
            )

        db_name = "ts-user-mongo" if service == "user" else "ts"

        return clients[service][db_name]

    yield database

    for client in clients.values():
        client.close()