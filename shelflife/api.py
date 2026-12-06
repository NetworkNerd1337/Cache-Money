#!/usr/bin/env python3
"""The ShelfLife catalog API: the storefront in front of the
cache.

`GET /products` and `GET /products/{id}` read through the
cache (`shelflife/reads.py`) and answer with an `X-Cache`
header — HIT, MISS, or STALE — so a learner can see which
path a request took. Writes (`POST`, `PUT`) go to the
database and invalidate the cached copies they make stale.

The cache is an accelerator, not a requirement. When no
Redis is configured the API runs on the in-memory stand-in;
when Redis is configured but unreachable it warns and runs
on the stand-in too. Either way the API still answers — the
database is the source of truth, and the cache only ever
makes reads faster.

Errors use one envelope, everywhere:

    {"error": {"code": "not_found", "message": "Product not found"}}

`create_app()` takes an optional cache and catalog so the
tests and the lab verify scripts can run the API against the
FakeCache and a throwaway database without a live Redis.

The `/admin/db-down` and `/admin/db-up` endpoints are lab
simulation switches, not part of the real API: they flip the
database outage Lab 05 teaches about.
"""

import os

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from . import cache as cache_module
from . import reads
from .store import Catalog, DatabaseError

VERSION = "1.0.0"


class ProductCreate(BaseModel):
    name: str = Field(min_length=1)
    price: float = Field(gt=0)
    stock: int = Field(ge=0)
    category: str = Field(min_length=1)


class ProductUpdate(BaseModel):
    name: str | None = None
    price: float | None = Field(default=None, gt=0)
    stock: int | None = Field(default=None, ge=0)
    category: str | None = None


def _envelope(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code, content={"error": {"code": code, "message": message}}
    )


def _make_cache():
    """A cache client: real Redis when configured, else the stand-in."""
    url = os.environ.get("REDIS_URL")
    if not url:
        return cache_module.FakeCache()
    try:
        client = cache_module.connect(url)
        client.ping()
        return client
    except Exception:
        print(
            "warning: Redis unreachable, running with an in-memory cache",
            flush=True,
        )
        return cache_module.FakeCache()


def invalidate_catalog(cache, product_id: str | None = None) -> None:
    """Drop every cached copy a write makes stale.

    A product write makes four copies stale: the product's
    fresh and stale entries, and the list's fresh and stale
    entries. Forgetting any of them is Lab 03.
    """
    keys = [cache_module.LIST_KEY, cache_module.LIST_STALE_KEY]
    if product_id is not None:
        keys += [
            cache_module.product_key(product_id),
            cache_module.stale_key(product_id),
        ]
    cache.delete(*keys)


def create_app(cache=None, catalog: Catalog | None = None) -> FastAPI:
    app = FastAPI(title="ShelfLife Catalog API")
    app.state.cache = cache if cache is not None else _make_cache()
    app.state.catalog = catalog if catalog is not None else Catalog()
    app.state.catalog.init_db()

    # Unmatched routes raise Starlette's HTTPException, while
    # routes raise FastAPI's subclass. Register the handler for
    # both, or unmatched paths bypass the envelope.
    @app.exception_handler(HTTPException)
    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(request: Request, exc: HTTPException):
        code = "not_found" if exc.status_code == 404 else "error"
        return _envelope(exc.status_code, code, str(exc.detail))

    @app.get("/")
    def root() -> dict:
        return {"name": "ShelfLife Catalog API", "docs": "/docs"}

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok", "version": VERSION}

    @app.get("/products")
    def list_products() -> JSONResponse:
        cache = app.state.cache
        catalog = app.state.catalog
        try:
            products, source = reads.list_products_cached(catalog, cache)
        except DatabaseError:
            return _envelope(
                503,
                "database_unavailable",
                "The database is down and nothing is cached",
            )
        return JSONResponse(content=products, headers={"X-Cache": source})

    @app.get("/products/{product_id}")
    def get_product(product_id: str) -> JSONResponse:
        cache = app.state.cache
        catalog = app.state.catalog
        try:
            product, source = reads.get_product_cached(catalog, cache, product_id)
        except DatabaseError:
            return _envelope(
                503,
                "database_unavailable",
                "The database is down and nothing is cached",
            )
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        return JSONResponse(content=product, headers={"X-Cache": source})

    @app.post("/products", status_code=201)
    def create_product(payload: ProductCreate) -> dict:
        product = app.state.catalog.create_product(
            payload.name, payload.price, payload.stock, payload.category
        )
        invalidate_catalog(app.state.cache)
        return product

    @app.put("/products/{product_id}")
    def update_product(product_id: str, payload: ProductUpdate) -> dict:
        product = app.state.catalog.update_product(
            product_id,
            name=payload.name,
            price=payload.price,
            stock=payload.stock,
            category=payload.category,
        )
        if product is None:
            raise HTTPException(status_code=404, detail="Product not found")
        invalidate_catalog(app.state.cache, product_id)
        return product

    @app.get("/cache-stats")
    def cache_stats() -> dict:
        return cache_module.cache_stats(app.state.cache)

    @app.post("/admin/db-down")
    def db_down() -> dict:
        """Lab switch: simulate the database going down (Lab 05)."""
        app.state.catalog.down = True
        return {"database": "down"}

    @app.post("/admin/db-up")
    def db_up() -> dict:
        """Lab switch: bring the database back (Lab 05)."""
        app.state.catalog.down = False
        return {"database": "up"}

    return app


app = create_app()
