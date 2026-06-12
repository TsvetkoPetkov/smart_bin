import argparse
import sqlite3
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.storage.stats_db import initialize_database, record_sorting_event

DEMO_IMAGE_PATH = "demo/sample"

DEMO_EVENTS = [
    {"hours_ago": 52, "raw_class": "paper", "final_category": "paper", "confidence": 0.94},
    {"hours_ago": 49, "raw_class": "cardboard", "final_category": "paper", "confidence": 0.89},
    {"hours_ago": 45, "raw_class": "plastic bottle", "final_category": "plastic_metal", "confidence": 0.97},
    {"hours_ago": 42, "raw_class": "metal", "final_category": "plastic_metal", "confidence": 0.91},
    {"hours_ago": 38, "raw_class": "glass", "final_category": "glass", "confidence": 0.87},
    {"hours_ago": 35, "raw_class": "food_waste", "final_category": "other", "confidence": 0.81},
    {"hours_ago": 29, "raw_class": "paper", "final_category": "paper", "confidence": 0.96},
    {"hours_ago": 24, "raw_class": "plastic bottle", "final_category": "plastic_metal", "confidence": 0.93},
    {"hours_ago": 21, "raw_class": "glass", "final_category": "glass", "confidence": 0.84},
    {"hours_ago": 17, "raw_class": "food_waste", "final_category": "other", "confidence": 0.76},
    {"hours_ago": 12, "raw_class": "cardboard", "final_category": "paper", "confidence": 0.88},
    {"hours_ago": 9, "raw_class": "metal", "final_category": "plastic_metal", "confidence": 0.98},
    {"hours_ago": 6, "raw_class": "glass", "final_category": "glass", "confidence": 0.90},
    {"hours_ago": 3, "raw_class": "paper", "final_category": "paper", "confidence": 0.92},
    {"hours_ago": 1, "raw_class": "food_waste", "final_category": "other", "confidence": 0.79},
]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Insert safe demo dashboard events into the Smart AI Bin SQLite database."
    )
    parser.add_argument(
        "--reset-demo-data",
        action="store_true",
        help="Delete existing demo/sample rows before inserting fresh demo events.",
    )
    return parser.parse_args()


def reset_demo_events(db_path: Path) -> int:
    """Delete only demo/sample rows, leaving real sorting events untouched."""
    with sqlite3.connect(db_path) as connection:
        cursor = connection.execute(
            "DELETE FROM sorting_events WHERE image_path = ?",
            (DEMO_IMAGE_PATH,),
        )
        connection.commit()
        return int(cursor.rowcount if cursor.rowcount is not None else 0)


def count_existing_demo_events(db_path: Path) -> int:
    """Return the number of existing demo/sample rows."""
    with sqlite3.connect(db_path) as connection:
        row = connection.execute(
            "SELECT COUNT(*) FROM sorting_events WHERE image_path = ?",
            (DEMO_IMAGE_PATH,),
        ).fetchone()
    return int(row[0]) if row else 0


def format_timestamp(hours_ago: int) -> str:
    """Generate realistic recent timestamps spread over the last few days."""
    timestamp = datetime.now(timezone.utc).astimezone() - timedelta(hours=hours_ago)
    return timestamp.isoformat(timespec="seconds")


def main() -> None:
    args = parse_args()
    config = load_config(PROJECT_ROOT / "configs" / "default.yaml")
    database_path = PROJECT_ROOT / config.get("database", {}).get("path", "data/smart_bin_stats.db")
    initialize_database(database_path)

    if args.reset_demo_data:
        deleted_count = reset_demo_events(database_path)
        print(f"Deleted {deleted_count} existing demo/sample events.")
    else:
        existing_demo_count = count_existing_demo_events(database_path)
        if existing_demo_count > 0:
            print(
                "Demo/sample events already exist. "
                "Use --reset-demo-data to replace them safely without touching real events."
            )
            print(f"Existing demo/sample event count: {existing_demo_count}")
            return

    category_counts: dict[str, int] = {
        "paper": 0,
        "plastic_metal": 0,
        "glass": 0,
        "other": 0,
    }

    for index, event in enumerate(DEMO_EVENTS, start=1):
        record_sorting_event(
            database_path,
            timestamp=format_timestamp(event["hours_ago"]),
            raw_yolo_class=event["raw_class"],
            final_category=event["final_category"],
            confidence=event["confidence"],
            routed_successfully=True,
            image_path=DEMO_IMAGE_PATH,
        )
        category_counts[event["final_category"]] += 1

    print("Dashboard demo data inserted successfully.")
    print(f"Database: {database_path}")
    print(f"Inserted events: {len(DEMO_EVENTS)}")
    print("Category counts:")
    for category, count in category_counts.items():
        print(f"  - {category}: {count}")


if __name__ == "__main__":
    main()
