"""SQLite persistence and snapshot-based undo for MistryBol."""

from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _db_path() -> str:
    """Resolve the database location at call time so tests can isolate it."""
    configured = os.getenv("MISTRYBOL_DB_PATH", "data/mistrybol.db")
    path = Path(configured)
    if not path.is_absolute():
        path = Path.cwd() / path
    path.parent.mkdir(parents=True, exist_ok=True)
    return str(path)


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(_db_path(), check_same_thread=False, timeout=10)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 10000")
    return connection


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _row_to_job(row: sqlite3.Row | dict[str, Any]) -> dict[str, Any]:
    data = dict(row)
    raw_items = data.pop("items_json")
    data["items"] = json.loads(raw_items)
    return data


def _select_job(connection: sqlite3.Connection, job_id: int) -> dict[str, Any] | None:
    row = connection.execute("SELECT * FROM job_cards WHERE id = ?", (job_id,)).fetchone()
    return _row_to_job(row) if row else None


def _seed_jobs(connection: sqlite3.Connection) -> None:
    now = _now()
    seeds = [
        ("Sharma ji", "Hero Splendor", [{"name": "Clutch Plate", "price": 1200}, {"name": "Engine Oil", "price": 650}], 1850, "Diagnosed"),
        ("Verma ji", "Honda Activa 6G", [{"name": "Front Brake Shoe", "price": 350}, {"name": "Air Filter", "price": 250}], 600, "Approved"),
        ("Khan bhai", "Bajaj Pulsar 150", [{"name": "Chain Sprocket Kit", "price": 1450}], 1450, "Ready"),
    ]
    connection.executemany(
        "INSERT INTO job_cards(customer_name, vehicle_model, items_json, total_estimate, status, created_at, updated_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        [(name, vehicle, json.dumps(items, ensure_ascii=False), total, status, now, now)
         for name, vehicle, items, total, status in seeds],
    )


def init_db() -> None:
    """Create schema and seed a fresh database once."""
    with _connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS job_cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                vehicle_model TEXT NOT NULL,
                items_json TEXT NOT NULL,
                total_estimate INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Diagnosed', 'Approved', 'Ready')),
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
        """)
        connection.execute("""
            CREATE TABLE IF NOT EXISTS action_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                snapshot_json TEXT NOT NULL,
                action_label TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)
        count = connection.execute("SELECT COUNT(*) FROM job_cards").fetchone()[0]
        if count == 0:
            _seed_jobs(connection)


def get_all_jobs() -> list[dict[str, Any]]:
    with _connect() as connection:
        rows = connection.execute("SELECT * FROM job_cards ORDER BY id DESC").fetchall()
    return [_row_to_job(row) for row in rows]


def get_summary_counts() -> dict[str, int]:
    with _connect() as connection:
        row = connection.execute("""
            SELECT COUNT(*) AS active,
                   SUM(CASE WHEN status = 'Diagnosed' THEN 1 ELSE 0 END) AS pending_approval,
                   SUM(CASE WHEN status = 'Ready' THEN 1 ELSE 0 END) AS ready
            FROM job_cards
        """).fetchone()
    return {"active": int(row["active"] or 0),
            "pending_approval": int(row["pending_approval"] or 0),
            "ready": int(row["ready"] or 0)}


def can_undo() -> bool:
    with _connect() as connection:
        row = connection.execute("SELECT 1 FROM action_history LIMIT 1").fetchone()
    return row is not None


def save_undo_snapshot(action_label: str) -> None:
    """Record complete pre-mutation state and retain at most 25 snapshots."""
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        rows = connection.execute("SELECT * FROM job_cards ORDER BY id").fetchall()
        snapshot = [dict(row) for row in rows]
        connection.execute(
            "INSERT INTO action_history(snapshot_json, action_label, created_at) VALUES (?, ?, ?)",
            (json.dumps(snapshot, ensure_ascii=False), action_label, _now()),
        )
        connection.execute("""
            DELETE FROM action_history
            WHERE id NOT IN (SELECT id FROM action_history ORDER BY id DESC LIMIT 25)
        """)


def restore_last_snapshot() -> str | None:
    """Atomically pop and restore the newest full-table snapshot."""
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        row = connection.execute(
            "SELECT id, snapshot_json, action_label FROM action_history ORDER BY id DESC LIMIT 1"
        ).fetchone()
        if row is None:
            return None
        snapshot = json.loads(row["snapshot_json"])
        connection.execute("DELETE FROM job_cards")
        for item in snapshot:
            connection.execute("""
                INSERT INTO job_cards(id, customer_name, vehicle_model, items_json,
                                      total_estimate, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (item["id"], item["customer_name"], item["vehicle_model"],
                  item["items_json"], item["total_estimate"], item["status"],
                  item["created_at"], item["updated_at"]))
        connection.execute("DELETE FROM action_history WHERE id = ?", (row["id"],))
        return str(row["action_label"])


def create_job(customer_name: str, vehicle_model: str, items: list[dict[str, Any]],
               total_estimate: int, status: str = "Diagnosed") -> dict[str, Any]:
    now = _now()
    with _connect() as connection:
        cursor = connection.execute("""
            INSERT INTO job_cards(customer_name, vehicle_model, items_json, total_estimate,
                                  status, created_at, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (customer_name, vehicle_model, json.dumps(items, ensure_ascii=False),
              int(total_estimate), status, now, now))
        job = _select_job(connection, int(cursor.lastrowid))
    assert job is not None
    return job


def add_item_to_job(job_id: int, item_name: str, item_price: int) -> dict[str, Any]:
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        job = _select_job(connection, job_id)
        if job is None:
            raise KeyError(f"Job {job_id} not found")
        items = list(job["items"])
        items.append({"name": item_name, "price": int(item_price)})
        connection.execute("""
            UPDATE job_cards SET items_json = ?, total_estimate = ?, updated_at = ? WHERE id = ?
        """, (json.dumps(items, ensure_ascii=False),
              int(job["total_estimate"]) + int(item_price), _now(), job_id))
        result = _select_job(connection, job_id)
    assert result is not None
    return result


def update_job_status(job_id: int, status: str) -> dict[str, Any]:
    if status not in {"Diagnosed", "Approved", "Ready"}:
        raise ValueError("Unsupported job status")
    with _connect() as connection:
        connection.execute("UPDATE job_cards SET status = ?, updated_at = ? WHERE id = ?",
                           (status, _now(), job_id))
        result = _select_job(connection, job_id)
    if result is None:
        raise KeyError(f"Job {job_id} not found")
    return result


def update_job_total(job_id: int, new_total: int) -> dict[str, Any]:
    """Adjust labor (or create a labor line) so line items equal the new total."""
    with _connect() as connection:
        connection.execute("BEGIN IMMEDIATE")
        job = _select_job(connection, job_id)
        if job is None:
            raise KeyError(f"Job {job_id} not found")
        items = list(job["items"])
        delta = int(new_total) - sum(int(item["price"]) for item in items)
        labor_index = next((i for i, item in enumerate(items)
                            if str(item["name"]).strip().lower() in {"labor", "labour", "mazdoori"}), None)
        if labor_index is None:
            items.append({"name": "Labor Adjustment", "price": delta})
        else:
            items[labor_index] = {**items[labor_index], "price": int(items[labor_index]["price"]) + delta}
        connection.execute("""
            UPDATE job_cards SET items_json = ?, total_estimate = ?, updated_at = ? WHERE id = ?
        """, (json.dumps(items, ensure_ascii=False), int(new_total), _now(), job_id))
        result = _select_job(connection, job_id)
    assert result is not None
    return result
