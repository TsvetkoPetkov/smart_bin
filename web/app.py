from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path

from flask import Flask, abort, g, redirect, render_template, request, send_from_directory, url_for

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.control.service_manager import (
    SERVICE_NAME,
    get_service_status,
    start_service,
    stop_service,
)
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

SERVICE_STATUS_COPY = {
    "active": {
        "label": "Running",
        "mode_label": "Running",
        "note_title": "Automatic mode is active",
        "note_message": f"The real {SERVICE_NAME} service is currently running.",
        "dot_class": "is-live",
        "state_status": "running",
    },
    "activating": {
        "label": "Starting",
        "mode_label": "Starting",
        "note_title": "Automatic mode is starting",
        "note_message": f"The real {SERVICE_NAME} service is starting.",
        "dot_class": "is-pending",
        "state_status": "starting",
    },
    "inactive": {
        "label": "Stopped",
        "mode_label": "Stopped",
        "note_title": "Automatic mode is stopped",
        "note_message": f"The real {SERVICE_NAME} service is currently inactive.",
        "dot_class": "",
        "state_status": "stopped",
    },
    "deactivating": {
        "label": "Stopping",
        "mode_label": "Stopping",
        "note_title": "Automatic mode is stopping",
        "note_message": f"The real {SERVICE_NAME} service is stopping.",
        "dot_class": "is-pending",
        "state_status": "stopping",
    },
    "failed": {
        "label": "Failed",
        "mode_label": "Failed",
        "note_title": "Automatic mode failed",
        "note_message": f"The real {SERVICE_NAME} service is in a failed state.",
        "dot_class": "is-failed",
        "state_status": "failed",
    },
    "unknown": {
        "label": "Unavailable",
        "mode_label": "Unavailable",
        "note_title": "Automatic mode is unavailable",
        "note_message": "The dashboard could not confirm the systemd service state on this host.",
        "dot_class": "",
        "state_status": "unknown",
    },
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


def describe_service_status(status_code: str, detail: str = "") -> dict:
    """Convert a raw systemd state into UI-safe labels and button rules."""
    normalized = status_code if status_code in SERVICE_STATUS_COPY else "unknown"
    copy = SERVICE_STATUS_COPY[normalized]
    can_start = normalized in {"inactive", "failed"}
    can_stop = normalized in {"active", "activating", "failed"}

    note_message = copy["note_message"]
    if normalized == "unknown" and detail:
        note_message = f"{note_message} Detail: {detail}"
    elif normalized == "failed" and detail:
        note_message = f"{note_message} Detail: {detail}"

    return {
        "code": normalized,
        "label": copy["label"],
        "mode_label": copy["mode_label"],
        "note_title": copy["note_title"],
        "note_message": note_message,
        "dot_class": copy["dot_class"],
        "state_status": copy["state_status"],
        "is_running": normalized in {"active", "activating"},
        "can_start": can_start,
        "can_stop": can_stop,
    }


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
        try:
            write_system_log(
                database_path,
                timestamp=datetime.now().astimezone().isoformat(timespec="seconds"),
                level=level,
                source=source,
                message=message,
            )
        except Exception as error:
            print(f"Failed to write system log entry: {error}", file=sys.stderr)

    def sync_reflected_state(service_view: dict, last_action: str) -> None:
        try:
            update_system_state(
                state_path,
                automatic_mode=service_view["is_running"],
                status=service_view["state_status"],
                last_action=last_action,
            )
        except Exception as error:
            log_event("ERROR", "web", f"Failed to reflect service state in system_state.json: {error}")

    @app.before_request
    def load_request_state() -> None:
        g.sidebar_state = load_system_state(state_path)
        service_result = get_service_status()
        g.service_result = service_result
        g.service_view = describe_service_status(service_result.status, service_result.message)

    @app.context_processor
    def inject_navigation() -> dict:
        return {
            "sidebar_state": g.sidebar_state,
            "sidebar_service": g.service_view,
            "display_label": display_label,
            "format_timestamp": format_timestamp,
        }

    @app.route("/")
    def index():
        latest_capture_url = None
        if latest_capture_path.exists():
            latest_capture_url = url_for("latest_capture_image")

        return render_template(
            "index.html",
            state=g.sidebar_state,
            service_view=g.service_view,
            latest_capture_url=latest_capture_url,
            current_page="control",
        )

    @app.post("/control/start")
    def start_automatic_mode():
        current_status = get_service_status()
        current_view = describe_service_status(current_status.status, current_status.message)

        if current_view["code"] in {"active", "activating"}:
            last_action = f"{SERVICE_NAME} is already {current_view['label'].lower()}."
            sync_reflected_state(current_view, last_action)
            log_event("INFO", "web", f"Start request ignored because {SERVICE_NAME} is already {current_view['code']}.")
            return redirect(url_for("index"))

        command_result = start_service()
        time.sleep(1.0)
        service_status = get_service_status()
        service_view = describe_service_status(service_status.status, service_status.message)

        if command_result.success and service_view["code"] in {"active", "activating"}:
            last_action = f"{SERVICE_NAME} start requested successfully."
            log_event("INFO", "web", f"Start request for {SERVICE_NAME} completed; service is {service_view['code']}.")
        else:
            last_action = f"Automatic mode start failed: {command_result.message}"
            log_event("ERROR", "web", f"Failed to start {SERVICE_NAME}: {command_result.message}")

        sync_reflected_state(service_view, last_action)
        return redirect(url_for("index"))

    @app.post("/control/stop")
    def stop_automatic_mode():
        current_status = get_service_status()
        current_view = describe_service_status(current_status.status, current_status.message)

        if current_view["code"] == "inactive":
            last_action = f"{SERVICE_NAME} is already stopped."
            sync_reflected_state(current_view, last_action)
            log_event("INFO", "web", f"Stop request ignored because {SERVICE_NAME} is already inactive.")
            return redirect(url_for("index"))

        if current_view["code"] == "deactivating":
            last_action = f"{SERVICE_NAME} is already stopping."
            sync_reflected_state(current_view, last_action)
            log_event("INFO", "web", f"Stop request ignored because {SERVICE_NAME} is already deactivating.")
            return redirect(url_for("index"))

        command_result = stop_service()
        time.sleep(1.0)
        service_status = get_service_status()
        service_view = describe_service_status(service_status.status, service_status.message)

        if command_result.success and service_view["code"] in {"inactive", "deactivating"}:
            last_action = f"{SERVICE_NAME} stop requested successfully."
            log_event("INFO", "web", f"Stop request for {SERVICE_NAME} completed; service is {service_view['code']}.")
        else:
            last_action = f"Automatic mode stop failed: {command_result.message}"
            log_event("ERROR", "web", f"Failed to stop {SERVICE_NAME}: {command_result.message}")

        sync_reflected_state(service_view, last_action)
        return redirect(url_for("index"))

    @app.route("/dashboard")
    def dashboard():
        stats = get_summary_stats(database_path)
        daily_activity = get_daily_activity(database_path, days=7)
        recent_events = list_recent_events(database_path, limit=12)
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
            state=g.sidebar_state,
            service_view=g.service_view,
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
