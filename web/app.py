from __future__ import annotations

import sys
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, redirect, render_template, request, send_from_directory, url_for

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.storage.stats_db import (
    get_daily_activity,
    get_summary_stats,
    initialize_database,
    list_recent_events,
)
from smart_bin.storage.system_logs import (
    get_system_log_counts,
    initialize_log_storage,
    list_system_logs,
    normalize_log_level,
    write_system_log,
)
from smart_bin.storage.system_state import ensure_state_file, load_system_state, update_system_state


DISPLAY_CATEGORY_LABELS = {
    "paper": "Paper",
    "plastic_metal": "Plastic & Metal",
    "glass": "Glass",
    "other": "Other",
    "food_waste": "Food waste",
}


def display_label(value: str | None) -> str:
    """Return a friendly display label for category or class text."""
    if value is None:
        return "N/A"

    normalized = value.strip().lower()
    return DISPLAY_CATEGORY_LABELS.get(normalized, value.replace("_", " ").title())


def format_timestamp(value: str | None) -> str:
    """Render ISO timestamps in a more readable format without changing storage."""
    if not value:
        return "No updates yet"

    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return value

    return parsed.strftime("%d %b %Y, %H:%M:%S")


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).resolve().parent / "templates"),
        static_folder=str(Path(__file__).resolve().parent / "static"),
    )

    config = load_config(PROJECT_ROOT / "configs" / "default.yaml")
    database_path = PROJECT_ROOT / config.get("database", {}).get("path", "data/smart_bin_stats.db")
    state_path = PROJECT_ROOT / config.get("system_state", {}).get("path", "data/system_state.json")
    latest_capture_path = PROJECT_ROOT / config.get("camera", {}).get("capture_output_path", "data/captures/latest.jpg")
    capture_directory = latest_capture_path.parent

    initialize_database(database_path)
    initialize_log_storage(database_path)
    ensure_state_file(state_path)

    def log_event(level: str, source: str, message: str) -> None:
        write_system_log(
            database_path,
            timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
            level=level,
            source=source,
            message=message,
        )

    @app.context_processor
    def inject_navigation() -> dict:
        state = load_system_state(state_path)
        return {
            "sidebar_state": state,
            "display_label": display_label,
            "format_timestamp": format_timestamp,
        }

    @app.route("/")
    def index():
        state = load_system_state(state_path)
        latest_capture_url = None
        if latest_capture_path.exists():
            latest_capture_url = url_for("latest_capture_image")

        return render_template(
            "index.html",
            state=state,
            latest_capture_url=latest_capture_url,
            current_page="control",
        )

    @app.post("/control/start")
    def start_automatic_mode():
        # TODO: Wire this state into the long-running automatic workflow loop.
        try:
            update_system_state(
                state_path,
                automatic_mode=True,
                status="running",
                last_action="Automatic mode requested from web control panel",
            )
        except Exception as error:
            log_event("ERROR", "web", f"Failed to request automatic mode start: {error}")
            raise

        log_event("INFO", "web", "Start button requested automatic mode.")
        return redirect(url_for("index"))

    @app.post("/control/stop")
    def stop_automatic_mode():
        # TODO: Wire this state into the long-running automatic workflow loop.
        try:
            update_system_state(
                state_path,
                automatic_mode=False,
                status="stopped",
                last_action="Automatic mode stop requested from web control panel",
            )
        except Exception as error:
            log_event("ERROR", "web", f"Failed to request automatic mode stop: {error}")
            raise

        log_event("INFO", "web", "Stop button requested automatic mode.")
        return redirect(url_for("index"))

    @app.route("/dashboard")
    def dashboard():
        stats = get_summary_stats(database_path)
        daily_activity = get_daily_activity(database_path, days=7)
        recent_events = list_recent_events(database_path, limit=12)
        state = load_system_state(state_path)
        chart_categories = ("paper", "plastic_metal", "glass", "other")
        chart_data = {
            "labels": [display_label(category) for category in chart_categories],
            "counts": [stats["category_counts"].get(category, 0) for category in chart_categories],
        }
        activity_chart_data = {
            "labels": [entry["date"] for entry in daily_activity],
            "counts": [entry["count"] for entry in daily_activity],
        }
        return render_template(
            "dashboard.html",
            stats=stats,
            recent_events=recent_events,
            state=state,
            chart_data=chart_data,
            activity_chart_data=activity_chart_data,
            current_page="dashboard",
        )

    @app.route("/logs")
    def logs():
        selected_level = normalize_log_level(request.args.get("level"))
        log_rows = list_system_logs(database_path, level=selected_level, limit=100)
        log_counts = get_system_log_counts(database_path)

        return render_template(
            "logs.html",
            log_rows=log_rows,
            log_counts=log_counts,
            selected_level=selected_level,
            selected_count=log_counts[selected_level] if selected_level else log_counts["ALL"],
            current_page="logs",
        )

    @app.route("/about")
    def about():
        return render_template("about.html", current_page="about")

    @app.route("/captures/latest")
    def latest_capture_image():
        if not latest_capture_path.exists():
            abort(404)
        return send_from_directory(capture_directory, latest_capture_path.name)

    return app


app = create_app()


if __name__ == "__main__":
    config = load_config(PROJECT_ROOT / "configs" / "default.yaml")
    web_config = config.get("web", {})
    app.run(
        host=web_config.get("host", "127.0.0.1"),
        port=int(web_config.get("port", 5000)),
        debug=bool(web_config.get("debug", False)),
    )
