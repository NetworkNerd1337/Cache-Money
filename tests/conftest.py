"""Shared fixtures: a fake cache, a throwaway catalog, and an
API client pointed at both.
"""

import pytest
from fastapi.testclient import TestClient

from shelflife import cache as cache_module
from shelflife.api import create_app
from shelflife.store import Catalog


@pytest.fixture()
def catalog(tmp_path):
    """A throwaway catalog, seeded, with no simulated latency."""
    cat = Catalog(tmp_path / "shelflife.db")
    cat.init_db()
    cat.latency_ms = 0
    yield cat
    cat.close()


@pytest.fixture()
def fake():
    """A fresh in-memory cache."""
    return cache_module.FakeCache()


@pytest.fixture()
def client(catalog, fake):
    """An API client pointed at the fake cache and catalog."""
    return TestClient(create_app(cache=fake, catalog=catalog))
