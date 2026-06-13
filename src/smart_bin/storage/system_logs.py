from __future__ import annotations

import sqlite3
from pathlib import Path


LOG_LEVELS = ("INFO", "WARNING", "ERROR")
DEFAULT_RETENTION_LIMIT = 5000
DEFAULT_DISPLAY_LIMIT = 100


def normalize_log_level(level: str | None) -> str | None:
    """Normalize a log level string for storage and filtering."""
    if level is None:
        return None

    normalized = level.strip().upper()
    if normalized in LOG_LEVELS:
        return normalized
    return None


def initialize_log_storage(db_path: str | Path) -> Path:
    """Ensure the technical system log table exists."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS system_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                level TEXT NOT NULL,
                source TEXT NOT NULL,
                message TEXT NOT NULL
            )
            """
        )
        connection.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_system_logs_level_id
            ON system_logs (level, id DESC)
            """
        )
        connection.commit()

    return path


def write_system_log(
    db_path: str | Path,
    *,
    timestamp: str,
    level: str,
    source: str,
    message: str,
    retention_limit: int = DEFAULT_RETENTION_LIMIT,
) -> bool:
    """Write one technical log entry without raising on failure."""
    normalized_level = normalize_log_level(level)
    if normalized_level is None:
        normalized_level = "INFO"

    try:
        path = initialize_log_storage(db_path)
        with sqlite3.connect(path) as connection:
            connection.execute(
                """
                INSERT INTO system_logs (timestamp, level, source, message)
                VALUES (?, ?, ?, ?)
                """,
                (
                    timestamp,
                    normalized_level,
                    source.strip().lower(),
                    message,
                ),
            )
            if retention_limit > 0:
                connection.execute(
                    """
                    DELETE FROM system_logs
                    WHERE id NOT IN (
                        SELECT id
                        FROM system_logs
                        ORDER BY id DESC
                        LIMIT ?
                    )
                    """,
                    (retention_limit,),
                )
            connection.commit()
        return True
    except Exception:
        return False


def list_system_logs(
    db_path: str | Path,
    *,
    level: str | None = None,
    limit: int = DEFAULT_DISPLAY_LIMIT,
) -> list[dict]:
    """Return recent technical logs, newest first."""
    path = initialize_log_storage(db_path)
    normalized_level = normalize_log_level(level)

    query = """
        SELECT timestamp, level, source, message
        FROM system_logs
    """
    parameters: tuple[object, ...]

    if normalized_level is not None:
        query += " WHERE level = ?"
        parameters = (normalized_level, limit)
    else:
        parameters = (limit,)

    query += " ORDER BY id DESC LIMIT ?"

    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(query, parameters).fetchall()

    return [dict(row) for row in rows]


def get_system_log_counts(db_path: str | Path) -> dict[str, int]:
    """Return total and per-level counts for technical logs."""
    path = initialize_log_storage(db_path)
    counts = {"ALL": 0, "INFO": 0, "WARNING": 0, "ERROR": 0}

    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row

        total_row = connection.execute(
            "SELECT COUNT(*) AS total_count FROM system_logs"
        ).fetchone()
        counts["ALL"] = int(total_row["total_count"]) if total_row else 0

        for row in connection.execute(
            """
            SELECT level, COUNT(*) AS item_count
            FROM system_logs
            GROUP BY level
            """
        ):
            level = str(row["level"]).upper()
            if level in counts:
                counts[level] = int(row["item_count"])

    return counts
