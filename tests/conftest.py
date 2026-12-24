import pytest

from ticket_analytics.db import get_engine
from ticket_analytics.generate_data import generate
from ticket_analytics.pipeline import build_database


@pytest.fixture(scope="session")
def engine():
    return get_engine()


@pytest.fixture(scope="module")
def big_db(engine):
    """Full pipeline on a mid-size synthetic dataset. Rebuilt per test module (tests share one database)."""
    data = generate(n_orders=1500, n_tickets=2500)
    stats = build_database(engine, data)
    return {"data": data, "stats": stats}
