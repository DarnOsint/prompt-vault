"""SQLite persistence layer for Prompt Vault."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .prompt import Prompt


class SQLiteStore:
    """Thin persistence layer backed by a single SQLite file."""

    def __init__(self, db_path: str | Path = "prompt_vault.db"):
        self._db_path = str(db_path)
        self._conn = sqlite3.connect(self._db_path)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._create_tables()

    # -- schema ------------------------------------------------------------

    def _create_tables(self) -> None:
        cur = self._conn.cursor()
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS prompts (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                content     TEXT NOT NULL,
                version     INTEGER NOT NULL DEFAULT 1,
                tags        TEXT NOT NULL DEFAULT '[]',
                metadata    TEXT NOT NULL DEFAULT '{}',
                template_vars TEXT NOT NULL DEFAULT '[]',
                created_at  TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_prompts_name ON prompts(name);

            CREATE TABLE IF NOT EXISTS versions (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_name TEXT NOT NULL,
                prompt_id   TEXT NOT NULL,
                version     INTEGER NOT NULL,
                content     TEXT NOT NULL,
                tags        TEXT NOT NULL DEFAULT '[]',
                metadata    TEXT NOT NULL DEFAULT '{}',
                template_vars TEXT NOT NULL DEFAULT '[]',
                created_at  TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_versions_name ON versions(prompt_name);

            CREATE TABLE IF NOT EXISTS ab_tests (
                id          TEXT PRIMARY KEY,
                name        TEXT NOT NULL,
                variant_a   TEXT NOT NULL,
                variant_b   TEXT NOT NULL,
                results     TEXT NOT NULL DEFAULT '{}',
                created_at  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS metrics (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt_name TEXT NOT NULL,
                event_type  TEXT NOT NULL,
                value       REAL,
                recorded_at TEXT NOT NULL
            );
            CREATE INDEX IF NOT EXISTS idx_metrics_name ON metrics(prompt_name);
            """
        )
        self._conn.commit()

    # -- prompt CRUD -------------------------------------------------------

    def save_prompt(self, prompt: Prompt) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO prompts
                (id, name, content, version, tags, metadata, template_vars, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prompt.id,
                prompt.name,
                prompt.content,
                prompt.version,
                json.dumps(prompt.tags),
                json.dumps(prompt.metadata),
                json.dumps(prompt.template_vars),
                prompt.created_at.isoformat(),
            ),
        )
        self._conn.commit()

    def load_prompt(self, name: str) -> Prompt | None:
        row = self._conn.execute(
            "SELECT * FROM prompts WHERE name = ?", (name,)
        ).fetchone()
        if row is None:
            return None
        return self._row_to_prompt(row)

    def list_prompts(self) -> list[Prompt]:
        rows = self._conn.execute("SELECT * FROM prompts ORDER BY name").fetchall()
        return [self._row_to_prompt(r) for r in rows]

    def search_prompts(self, query: str) -> list[Prompt]:
        like = f"%{query}%"
        rows = self._conn.execute(
            "SELECT * FROM prompts WHERE name LIKE ? OR content LIKE ? OR tags LIKE ?",
            (like, like, like),
        ).fetchall()
        return [self._row_to_prompt(r) for r in rows]

    def delete_prompt(self, name: str) -> bool:
        cur = self._conn.execute("DELETE FROM prompts WHERE name = ?", (name,))
        self._conn.commit()
        return cur.rowcount > 0

    # -- version storage ---------------------------------------------------

    def save_version(self, prompt: Prompt) -> None:
        self._conn.execute(
            """
            INSERT INTO versions
                (prompt_name, prompt_id, version, content, tags, metadata, template_vars, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                prompt.name,
                prompt.id,
                prompt.version,
                prompt.content,
                json.dumps(prompt.tags),
                json.dumps(prompt.metadata),
                json.dumps(prompt.template_vars),
                prompt.created_at.isoformat(),
            ),
        )
        self._conn.commit()

    def load_version(self, name: str, version: int) -> Prompt | None:
        row = self._conn.execute(
            "SELECT * FROM versions WHERE prompt_name = ? AND version = ?",
            (name, version),
        ).fetchone()
        if row is None:
            return None
        return Prompt(
            id=row["prompt_id"],
            name=row["prompt_name"],
            content=row["content"],
            version=row["version"],
            tags=json.loads(row["tags"]),
            metadata=json.loads(row["metadata"]),
            template_vars=json.loads(row["template_vars"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def list_versions(self, name: str) -> list[Prompt]:
        rows = self._conn.execute(
            "SELECT * FROM versions WHERE prompt_name = ? ORDER BY version",
            (name,),
        ).fetchall()
        return [
            Prompt(
                id=r["prompt_id"],
                name=r["prompt_name"],
                content=r["content"],
                version=r["version"],
                tags=json.loads(r["tags"]),
                metadata=json.loads(r["metadata"]),
                template_vars=json.loads(r["template_vars"]),
                created_at=datetime.fromisoformat(r["created_at"]),
            )
            for r in rows
        ]

    # -- A/B test storage --------------------------------------------------

    def save_ab_test(self, test_id: str, name: str, variant_a: str, variant_b: str, results: dict, created_at: datetime) -> None:
        self._conn.execute(
            """
            INSERT OR REPLACE INTO ab_tests (id, name, variant_a, variant_b, results, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (test_id, name, variant_a, variant_b, json.dumps(results), created_at.isoformat()),
        )
        self._conn.commit()

    def load_ab_test(self, test_id: str) -> dict[str, Any] | None:
        row = self._conn.execute("SELECT * FROM ab_tests WHERE id = ?", (test_id,)).fetchone()
        if row is None:
            return None
        return {
            "id": row["id"],
            "name": row["name"],
            "variant_a": row["variant_a"],
            "variant_b": row["variant_b"],
            "results": json.loads(row["results"]),
            "created_at": row["created_at"],
        }

    # -- metrics storage ---------------------------------------------------

    def record_metric(self, prompt_name: str, event_type: str, value: float | None = None) -> None:
        self._conn.execute(
            "INSERT INTO metrics (prompt_name, event_type, value, recorded_at) VALUES (?, ?, ?, ?)",
            (prompt_name, event_type, value, datetime.now(timezone.utc).isoformat()),
        )
        self._conn.commit()

    def get_metrics(self, prompt_name: str, event_type: str | None = None) -> list[dict[str, Any]]:
        if event_type:
            rows = self._conn.execute(
                "SELECT * FROM metrics WHERE prompt_name = ? AND event_type = ? ORDER BY recorded_at",
                (prompt_name, event_type),
            ).fetchall()
        else:
            rows = self._conn.execute(
                "SELECT * FROM metrics WHERE prompt_name = ? ORDER BY recorded_at",
                (prompt_name,),
            ).fetchall()
        return [
            {"prompt_name": r["prompt_name"], "event_type": r["event_type"], "value": r["value"], "recorded_at": r["recorded_at"]}
            for r in rows
        ]

    # -- helpers -----------------------------------------------------------

    @staticmethod
    def _row_to_prompt(row: sqlite3.Row) -> Prompt:
        return Prompt(
            id=row["id"],
            name=row["name"],
            content=row["content"],
            version=row["version"],
            tags=json.loads(row["tags"]),
            metadata=json.loads(row["metadata"]),
            template_vars=json.loads(row["template_vars"]),
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def close(self) -> None:
        self._conn.close()
