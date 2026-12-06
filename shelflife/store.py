#!/usr/bin/env python3
"""The catalog: the database the cache sits in front of.

SQLite, one file, one table. The catalog is deliberately
slow and countable: every read takes `latency_ms` (a
simulated query time, so a stampede is visible in the
numbers) and increments `query_count` (so a lab can prove
how many times the database was actually hit).

`down` is the outage switch Lab 05 uses: when it is True
every query raises DatabaseError, the way a real database
being unreachable would. The API's admin endpoints flip it
on the live stack; the tests and verify scripts set it
directly.
"""

import json
import os
import sqlite3
import threading
import time
from pathlib import Path


class DatabaseError(Exception):
    """The database could not answer — down, unreachable, gone."""


DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "shelflife.db"
SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "seed.json"


class Catalog:
    """A SQLite product catalog."""

    def __init__(self, db_path: str | Path | None = None):
        path = db_path or os.environ.get("SHELFLIFE_DB") or DEFAULT_DB_PATH
        self.db_path = Path(path)
        self.latency_ms = 50
        self.query_count = 0
        self.down = False
        self._lock = threading.Lock()
        self._connection: sqlite3.Connection | None = None

    def _connect(self) -> sqlite3.Connection:
        if self._connection is None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._connection = sqlite3.connect(
                self.db_path, check_same_thread=False
            )
            self._connection.row_factory = sqlite3.Row
        return self._connection

    def init_db(self) -> None:
        """Create the table and seed it, if it is empty."""
        with self._lock:
            conn = self._connect()
            conn.execute(
                """CREATE TABLE IF NOT EXISTS products (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    price REAL NOT NULL,
                    stock INTEGER NOT NULL,
                    category TEXT NOT NULL
                )"""
            )
            count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
            if count == 0:
                for product in json.loads(SEED_PATH.read_text(encoding="utf-8")):
                    conn.execute(
                        "INSERT INTO products (id, name, price, stock, category)"
                        " VALUES (?, ?, ?, ?, ?)",
                        (
                            product["id"],
                            product["name"],
                            product["price"],
                            product["stock"],
                            product["category"],
                        ),
                    )
            conn.commit()

    def reset_counters(self) -> None:
        self.query_count = 0

    def _query(self, sql: str, params: tuple = ()) -> list[sqlite3.Row]:
        if self.down:
            raise DatabaseError("the database is down")
        time.sleep(self.latency_ms / 1000)
        with self._lock:
            self.query_count += 1
            return self._connect().execute(sql, params).fetchall()

    def _write(self, sql: str, params: tuple = ()) -> None:
        if self.down:
            raise DatabaseError("the database is down")
        with self._lock:
            self._connect().execute(sql, params)
            self._connect().commit()

    @staticmethod
    def _row_to_dict(row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "name": row["name"],
            "price": row["price"],
            "stock": row["stock"],
            "category": row["category"],
        }

    def list_products(self) -> list[dict]:
        rows = self._query("SELECT * FROM products ORDER BY id")
        return [self._row_to_dict(row) for row in rows]

    def get_product(self, product_id: str) -> dict | None:
        rows = self._query(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        )
        return self._row_to_dict(rows[0]) if rows else None

    def create_product(
        self, name: str, price: float, stock: int, category: str
    ) -> dict:
        rows = self._query("SELECT id FROM products ORDER BY id")
        taken = {row["id"] for row in rows}
        number = 1001
        while f"P-{number}" in taken:
            number += 1
        product_id = f"P-{number}"
        self._write(
            "INSERT INTO products (id, name, price, stock, category)"
            " VALUES (?, ?, ?, ?, ?)",
            (product_id, name, price, stock, category),
        )
        return {
            "id": product_id,
            "name": name,
            "price": price,
            "stock": stock,
            "category": category,
        }

    def update_product(self, product_id: str, **fields) -> dict | None:
        allowed = {"name", "price", "stock", "category"}
        changes = {k: v for k, v in fields.items() if k in allowed and v is not None}
        if not changes:
            return self.get_product(product_id)
        assignments = ", ".join(f"{key} = ?" for key in changes)
        self._write(
            f"UPDATE products SET {assignments} WHERE id = ?",
            (*changes.values(), product_id),
        )
        return self.get_product(product_id)

    def close(self) -> None:
        if self._connection is not None:
            self._connection.close()
            self._connection = None
