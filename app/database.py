import sqlite3
import pathlib
from contextlib import contextmanager
from typing import Generator


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path
        pathlib.Path(db_path).parent.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def connect(self) -> Generator[sqlite3.Connection, None, None]:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA busy_timeout = 5000")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def run_migrations(self, migrations_dir: str = "migrations"):
        for sql_file in sorted(pathlib.Path(migrations_dir).glob("*.sql")):
            with self.connect() as conn:
                conn.executescript(sql_file.read_text())

    # === View CRUD ===

    def create_view(self, v: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO views (id, name, match_clients, recursion, allow_transfer) VALUES (?, ?, ?, ?, ?)",
                (v["id"], v["name"], v["match_clients"], int(v["recursion"]), v["allow_transfer"]),
            )

    def get_view(self, view_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, name, match_clients, recursion, allow_transfer, created_at, updated_at FROM views WHERE id = ?",
                (view_id,),
            ).fetchone()
            return self._row_to_view(row) if row else None

    def get_view_by_name(self, name: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, name, match_clients, recursion, allow_transfer, created_at, updated_at FROM views WHERE name = ?",
                (name,),
            ).fetchone()
            return self._row_to_view(row) if row else None

    def list_views(self, limit: int = 100, offset: int = 0) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, name, match_clients, recursion, allow_transfer, created_at, updated_at FROM views ORDER BY name LIMIT ? OFFSET ?",
                (limit, offset),
            ).fetchall()
            return [self._row_to_view(r) for r in rows]

    def update_view(self, v: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE views SET name = ?, match_clients = ?, recursion = ?, allow_transfer = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (v["name"], v["match_clients"], int(v["recursion"]), v["allow_transfer"], v["id"]),
            )

    def delete_view(self, view_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM views WHERE id = ?", (view_id,))

    def _row_to_view(self, row: sqlite3.Row) -> dict:
        return {
            "id": row["id"],
            "name": row["name"],
            "match_clients": row["match_clients"],
            "recursion": bool(row["recursion"]),
            "allow_transfer": row["allow_transfer"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    # === Zone CRUD ===

    def create_zone(self, z: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO zones (id, view_id, name, type, file_path, allow_update) VALUES (?, ?, ?, ?, ?, ?)",
                (z["id"], z["view_id"], z["name"], z["type"], z.get("file_path"), z["allow_update"]),
            )

    def get_zone(self, zone_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, view_id, name, type, file_path, allow_update, created_at, updated_at FROM zones WHERE id = ?",
                (zone_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_zones_by_view(self, view_id: str, limit: int = 100, offset: int = 0) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, view_id, name, type, file_path, allow_update, created_at, updated_at FROM zones WHERE view_id = ? ORDER BY name LIMIT ? OFFSET ?",
                (view_id, limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_zone(self, z: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE zones SET name = ?, type = ?, file_path = ?, allow_update = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (z["name"], z["type"], z.get("file_path"), z["allow_update"], z["id"]),
            )

    def delete_zone(self, zone_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM zones WHERE id = ?", (zone_id,))

    def get_zone_by_view_and_name(self, view_id: str, name: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, view_id, name, type, file_path, allow_update, created_at, updated_at FROM zones WHERE view_id = ? AND name = ?",
                (view_id, name),
            ).fetchone()
            return dict(row) if row else None

    # === Record CRUD ===

    def create_record(self, r: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO records (id, zone_id, name, type, ttl, priority, weight, port, target) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    r["id"],
                    r["zone_id"],
                    r["name"],
                    r["type"],
                    r["ttl"],
                    r.get("priority"),
                    r.get("weight"),
                    r.get("port"),
                    r["target"],
                ),
            )

    def get_record(self, record_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT id, zone_id, name, type, ttl, priority, weight, port, target, created_at, updated_at FROM records WHERE id = ?",
                (record_id,),
            ).fetchone()
            return dict(row) if row else None

    def list_records_by_zone(self, zone_id: str, limit: int = 500, offset: int = 0) -> list[dict]:
        with self.connect() as conn:
            rows = conn.execute(
                "SELECT id, zone_id, name, type, ttl, priority, weight, port, target, created_at, updated_at FROM records WHERE zone_id = ? ORDER BY name, type LIMIT ? OFFSET ?",
                (zone_id, limit, offset),
            ).fetchall()
            return [dict(r) for r in rows]

    def update_record(self, r: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                "UPDATE records SET name = ?, type = ?, ttl = ?, priority = ?, weight = ?, port = ?, target = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?",
                (
                    r["name"],
                    r["type"],
                    r["ttl"],
                    r.get("priority"),
                    r.get("weight"),
                    r.get("port"),
                    r["target"],
                    r["id"],
                ),
            )

    def delete_record(self, record_id: str) -> None:
        with self.connect() as conn:
            conn.execute("DELETE FROM records WHERE id = ?", (record_id,))

    # === SOA CRUD ===

    def upsert_soa_params(self, p: dict) -> None:
        with self.connect() as conn:
            conn.execute(
                """INSERT INTO soa_params (zone_id, primary_ns, admin_email, serial, refresh, retry, expire, minimum_ttl)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                   ON CONFLICT(zone_id) DO UPDATE SET
                   primary_ns = excluded.primary_ns, admin_email = excluded.admin_email,
                   serial = excluded.serial, refresh = excluded.refresh, retry = excluded.retry,
                   expire = excluded.expire, minimum_ttl = excluded.minimum_ttl""",
                (
                    p["zone_id"],
                    p["primary_ns"],
                    p["admin_email"],
                    p["serial"],
                    p["refresh"],
                    p["retry"],
                    p["expire"],
                    p["minimum_ttl"],
                ),
            )

    def get_soa_params(self, zone_id: str) -> dict | None:
        with self.connect() as conn:
            row = conn.execute(
                "SELECT zone_id, primary_ns, admin_email, serial, refresh, retry, expire, minimum_ttl FROM soa_params WHERE zone_id = ?",
                (zone_id,),
            ).fetchone()
            return dict(row) if row else None

    def increment_soa_serial(self, zone_id: str) -> None:
        with self.connect() as conn:
            conn.execute("UPDATE soa_params SET serial = serial + 1 WHERE zone_id = ?", (zone_id,))
