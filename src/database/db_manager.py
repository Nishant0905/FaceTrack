"""
db_manager.py – SQLite database manager for persons, embeddings, and attendance.

Schema:
  persons      (id, name, created_at)
  embeddings   (id, person_id FK, image_path, embedding BLOB, created_at)
  attendance   (id, person_name, timestamp, camera_id, confidence, status)
"""

import csv
import os
import sqlite3
import time
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np

from src.utils.constants import ATTENDANCE_CSV_PATH, DATABASE_PATH, LOGS_DIR
from src.utils.logger import get_logger

log = get_logger(__name__)


class DatabaseManager:
    """Thread-safe (via per-call connections) SQLite manager."""

    def __init__(self, db_path: str = DATABASE_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_schema()
        log.info("Database initialised at %s", db_path)

    # ------------------------------------------------------------------
    # Connection & schema
    # ------------------------------------------------------------------

    def _connect(self) -> sqlite3.Connection:
        """Create a new connection (safe for multi-thread use)."""
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    def _init_schema(self):
        """Create tables if they do not already exist."""
        conn = self._connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS persons (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    name        TEXT    NOT NULL UNIQUE,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime'))
                );

                CREATE TABLE IF NOT EXISTS embeddings (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_id   INTEGER NOT NULL,
                    image_path  TEXT    NOT NULL UNIQUE,
                    embedding   BLOB    NOT NULL,
                    created_at  TEXT    NOT NULL DEFAULT (datetime('now','localtime')),
                    FOREIGN KEY (person_id) REFERENCES persons(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS attendance (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    person_name TEXT    NOT NULL,
                    timestamp   TEXT    NOT NULL,
                    camera_id   INTEGER NOT NULL DEFAULT 0,
                    confidence  REAL    NOT NULL DEFAULT 0.0,
                    status      TEXT    NOT NULL DEFAULT 'Present'
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Persons CRUD
    # ------------------------------------------------------------------

    def add_person(self, name: str) -> int:
        """Add a person. Returns person id. If exists, returns existing id."""
        conn = self._connect()
        try:
            cur = conn.execute("SELECT id FROM persons WHERE name = ?", (name,))
            row = cur.fetchone()
            if row:
                return row[0]
            cur = conn.execute("INSERT INTO persons (name) VALUES (?)", (name,))
            conn.commit()
            pid = cur.lastrowid
            log.info("Added person '%s' with id=%d", name, pid)
            return pid
        finally:
            conn.close()

    def delete_person(self, name: str) -> bool:
        """Delete a person and cascade-delete their embeddings."""
        conn = self._connect()
        try:
            cur = conn.execute("DELETE FROM persons WHERE name = ?", (name,))
            conn.commit()
            deleted = cur.rowcount > 0
            if deleted:
                log.info("Deleted person '%s' from DB", name)
            return deleted
        finally:
            conn.close()

    def get_all_persons(self) -> List[Tuple[int, str, str]]:
        """Return list of (id, name, created_at)."""
        conn = self._connect()
        try:
            rows = conn.execute(
                "SELECT id, name, created_at FROM persons ORDER BY name"
            ).fetchall()
            return rows
        finally:
            conn.close()

    def get_person_id(self, name: str) -> Optional[int]:
        """Return person id or None."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT id FROM persons WHERE name = ?", (name,)
            ).fetchone()
            return row[0] if row else None
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Embeddings CRUD
    # ------------------------------------------------------------------

    def add_embedding(
        self, person_id: int, image_path: str, embedding: np.ndarray
    ) -> int:
        """Store a face embedding blob. Returns embedding row id."""
        conn = self._connect()
        try:
            blob = embedding.astype(np.float64).tobytes()
            cur = conn.execute(
                "INSERT OR REPLACE INTO embeddings (person_id, image_path, embedding) VALUES (?, ?, ?)",
                (person_id, image_path, blob),
            )
            conn.commit()
            return cur.lastrowid
        finally:
            conn.close()

    def get_all_embeddings(self) -> Dict[str, List[np.ndarray]]:
        """
        Return a dict mapping person name → list of embedding arrays.
        Used at startup / recognition time.
        """
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT p.name, e.embedding
                FROM embeddings e
                JOIN persons p ON p.id = e.person_id
                ORDER BY p.name
                """
            ).fetchall()

            result: Dict[str, List[np.ndarray]] = {}
            for name, blob in rows:
                arr = np.frombuffer(blob, dtype=np.float64)
                result.setdefault(name, []).append(arr)
            return result
        finally:
            conn.close()

    def get_image_paths_for_person(self, person_name: str) -> List[str]:
        """Return list of image paths stored for a person."""
        conn = self._connect()
        try:
            rows = conn.execute(
                """
                SELECT e.image_path
                FROM embeddings e
                JOIN persons p ON p.id = e.person_id
                WHERE p.name = ?
                """,
                (person_name,),
            ).fetchall()
            return [r[0] for r in rows]
        finally:
            conn.close()

    def get_stored_image_paths(self) -> set:
        """Return set of all stored image paths (for sync checks)."""
        conn = self._connect()
        try:
            rows = conn.execute("SELECT image_path FROM embeddings").fetchall()
            return {r[0] for r in rows}
        finally:
            conn.close()

    def delete_embeddings_for_person(self, person_name: str) -> int:
        """Delete all embeddings for a person. Returns count deleted."""
        conn = self._connect()
        try:
            pid = self.get_person_id(person_name)
            if pid is None:
                return 0
            cur = conn.execute("DELETE FROM embeddings WHERE person_id = ?", (pid,))
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()

    def delete_embedding_by_path(self, image_path: str) -> bool:
        """Delete a single embedding by its image_path."""
        conn = self._connect()
        try:
            cur = conn.execute(
                "DELETE FROM embeddings WHERE image_path = ?", (image_path,)
            )
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()

    def count_embeddings_for_person(self, person_name: str) -> int:
        """Return the number of embeddings stored for a person."""
        conn = self._connect()
        try:
            row = conn.execute(
                """
                SELECT COUNT(*)
                FROM embeddings e
                JOIN persons p ON p.id = e.person_id
                WHERE p.name = ?
                """,
                (person_name,),
            ).fetchone()
            return row[0] if row else 0
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Attendance CRUD
    # ------------------------------------------------------------------

    def log_attendance(
        self,
        person_name: str,
        camera_id: int = 0,
        confidence: float = 0.0,
        status: str = "Present",
    ) -> int:
        """Insert an attendance record. Also appends to CSV. Returns row id."""
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = self._connect()
        try:
            cur = conn.execute(
                "INSERT INTO attendance (person_name, timestamp, camera_id, confidence, status) "
                "VALUES (?, ?, ?, ?, ?)",
                (person_name, now, camera_id, confidence, status),
            )
            conn.commit()
            row_id = cur.lastrowid
        finally:
            conn.close()

        # Append to CSV
        self._append_csv(person_name, now, camera_id, confidence, status)
        return row_id

    def _append_csv(self, name, timestamp, camera_id, confidence, status):
        """Append a row to the attendance CSV file."""
        os.makedirs(LOGS_DIR, exist_ok=True)
        file_exists = os.path.isfile(ATTENDANCE_CSV_PATH)
        try:
            with open(ATTENDANCE_CSV_PATH, "a", newline="") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(
                        ["Name", "Timestamp", "Camera_ID", "Confidence", "Status"]
                    )
                writer.writerow([name, timestamp, camera_id, f"{confidence:.4f}", status])
        except OSError as exc:
            log.error("Failed to write CSV: %s", exc)

    def get_attendance_logs(
        self,
        name_filter: str = "",
        date_filter: str = "",
        limit: int = 1000,
    ) -> List[Tuple]:
        """
        Query attendance logs with optional filters.

        Parameters
        ----------
        name_filter : str – substring match on person_name (case-insensitive)
        date_filter : str – date string in YYYY-MM-DD format
        limit : int – max rows

        Returns list of (id, person_name, timestamp, camera_id, confidence, status).
        """
        conn = self._connect()
        try:
            query = "SELECT id, person_name, timestamp, camera_id, confidence, status FROM attendance WHERE 1=1"
            params: list = []
            if name_filter:
                query += " AND person_name LIKE ?"
                params.append(f"%{name_filter}%")
            if date_filter:
                query += " AND timestamp LIKE ?"
                params.append(f"{date_filter}%")
            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)
            return conn.execute(query, params).fetchall()
        finally:
            conn.close()

    def clear_attendance(self):
        """Delete all attendance records from DB and clear CSV."""
        conn = self._connect()
        try:
            conn.execute("DELETE FROM attendance")
            conn.commit()
        finally:
            conn.close()

        # Clear CSV
        try:
            if os.path.isfile(ATTENDANCE_CSV_PATH):
                os.remove(ATTENDANCE_CSV_PATH)
                log.info("Cleared attendance CSV")
        except OSError:
            pass

    def get_today_attendance_count(self) -> int:
        """Return number of attendance records logged today."""
        today = datetime.now().strftime("%Y-%m-%d")
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT COUNT(*) FROM attendance WHERE timestamp LIKE ?",
                (f"{today}%",),
            ).fetchone()
            return row[0] if row else 0
        finally:
            conn.close()

    def total_persons(self) -> int:
        conn = self._connect()
        try:
            row = conn.execute("SELECT COUNT(*) FROM persons").fetchone()
            return row[0] if row else 0
        finally:
            conn.close()

    def total_embeddings(self) -> int:
        conn = self._connect()
        try:
            row = conn.execute("SELECT COUNT(*) FROM embeddings").fetchone()
            return row[0] if row else 0
        finally:
            conn.close()

    # ------------------------------------------------------------------
    # Maintenance
    # ------------------------------------------------------------------

    def reset_all(self):
        """Drop and recreate all tables (factory reset)."""
        conn = self._connect()
        try:
            conn.executescript(
                """
                DROP TABLE IF EXISTS attendance;
                DROP TABLE IF EXISTS embeddings;
                DROP TABLE IF EXISTS persons;
                """
            )
            conn.commit()
        finally:
            conn.close()
        self._init_schema()
        self.clear_attendance()
        log.info("Database reset complete")
