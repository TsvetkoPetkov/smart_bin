from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path


DEFAULT_CATEGORIES = ("paper", "plastic_metal", "glass", "other")


def initialize_database(db_path: str | Path) -> Path:
    """Create the SQLite database and sorting events table if missing."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sorting_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                raw_yolo_class TEXT,
                final_category TEXT NOT NULL,
                confidence REAL,
                routed_successfully INTEGER NOT NULL DEFAULT 0,
                image_path TEXT
            )
            """
        )
        connection.commit()

    return path


def record_sorting_event(
    db_path: str | Path,
    *,
    timestamp: str,
    raw_yolo_class: str | None,
    final_category: str,
    confidence: float | None,
    routed_successfully: bool,
    image_path: str | None,
) -> None:
    """Insert one sorting event row."""
    path = initialize_database(db_path)

    with sqlite3.connect(path) as connection:
        connection.execute(
            """
            INSERT INTO sorting_events (
                timestamp,
                raw_yolo_class,
                final_category,
                confidence,
                routed_successfully,
                image_path
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                timestamp,
                raw_yolo_class,
                final_category,
                confidence,
                int(routed_successfully),
                image_path,
            ),
        )
        connection.commit()


def get_summary_stats(db_path: str | Path) -> dict:
    """Return total counts and per-category statistics for the dashboard."""
    path = initialize_database(db_path)
    counts = {category: 0 for category in DEFAULT_CATEGORIES}

    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row

        total_row = connection.execute(
            "SELECT COUNT(*) AS total_items FROM sorting_events"
        ).fetchone()
        total_items = int(total_row["total_items"]) if total_row else 0

        average_row = connection.execute(
            "SELECT AVG(confidence) AS average_confidence FROM sorting_events WHERE confidence IS NOT NULL"
        ).fetchone()
        average_confidence = (
            float(average_row["average_confidence"])
            if average_row and average_row["average_confidence"] is not None
            else None
        )

        success_row = connection.execute(
            "SELECT COUNT(*) AS routed_successes FROM sorting_events WHERE routed_successfully = 1"
        ).fetchone()
        routed_successes = int(success_row["routed_successes"]) if success_row else 0

        for row in connection.execute(
            """
            SELECT final_category, COUNT(*) AS item_count
            FROM sorting_events
            GROUP BY final_category
            """
        ):
            category = row["final_category"]
            if category in counts:
                counts[category] = int(row["item_count"])

    category_percentages = {
        category: (count / total_items * 100.0) if total_items else 0.0
        for category, count in counts.items()
    }

    return {
        "total_items": total_items,
        "category_counts": counts,
        "category_percentages": category_percentages,
        "average_confidence": average_confidence,
        "routed_successes": routed_successes,
    }


def list_recent_events(db_path: str | Path, limit: int = 10) -> list[dict]:
    """Return recent sorting events ordered by newest first."""
    path = initialize_database(db_path)

    with sqlite3.connect(path) as connection:
        connection.row_factory = sqlite3.Row
        rows = connection.execute(
            """
            SELECT
                timestamp,
                raw_yolo_class,
                final_category,
                confidence,
                routed_successfully,
                image_path
            FROM sorting_events
            ORDER BY id DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()

    return [dict(row) for row in rows]


def get_daily_activity(db_path: str | Path, days: int = 7) -> list[dict[str, str | int]]:
    """Return chronological daily sorting counts for the requested number of days."""
    path = initialize_database(db_path)
    today = datetime.now().astimezone().date()
    date_window = [today - timedelta(days=offset) for offset in range(days - 1, -1, -1)]
    counts_by_day = {day: 0 for day in date_window}

    with sqlite3.connect(path) as connection:
        rows = connection.execute("SELECT timestamp FROM sorting_events").fetchall()

    for (timestamp_value,) in rows:
        if not timestamp_value:
            continue
        try:
            parsed_date = datetime.fromisoformat(str(timestamp_value)).date()
        except ValueError:
            continue

        if parsed_date in counts_by_day:
            counts_by_day[parsed_date] += 1

    return [
        {
            "date": day.strftime("%d %b"),
            "count": counts_by_day[day],
        }
        for day in date_window
    ]
