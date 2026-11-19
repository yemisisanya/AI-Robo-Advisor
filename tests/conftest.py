import pytest
from fastapi.testclient import TestClient

from app.core.data import get_market_data
from app.main import app


@pytest.fixture(scope="session")
def data():
    return get_market_data()


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


COMPLETE_ANSWERS = {
    "horizon": "7to15",
    "withdrawals": "none",
    "emergency_fund": "gte3m",
    "income": "steady",
    "drop_reaction": "hold",
    "range_choice": "b",
    "goal": "balanced",
    "experience": "some",
}
