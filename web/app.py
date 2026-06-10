from __future__ import annotations

import sys
from pathlib import Path

from flask import Flask, redirect, render_template, url_for

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.storage.stats_db import get_summary_stats, initialize_database, list_recent_events
from smart_bin.storage.system_state import ensure_state_file, load_system_state, update_system_state


def create_app() -> Flask:
    app = Flask(
        __name__,
        template_folder=str(Path(__file__).resolve().parent / "templates"),
        static_folder=str(Path(__file__).resolve().parent / "static"),
    )

    config = load_config(PROJECT_ROOT / "configs" / "default.yaml")
    database_path = PROJECT_ROOT / config.get("database", {}).get("path", "data/smart_bin_stats.db")
    state_path = PROJECT_ROOT / config.get("system_state", {}).get("path", "data/system_state.json")

    initialize_database(database_path)
    ensure_state_file(state_path)

    @app.route("/")
    def index():
        state = load_system_state(state_path)
        return render_template("index.html", state=state)

    @app.post("/control/start")
    def start_automatic_mode():
        # TODO: Wire this state into the long-running automatic workflow loop.
        update_system_state(
            state_path,
            automatic_mode=True,
            status="running",
            last_action="Automatic mode requested from web control panel",
        )
        return redirect(url_for("index"))

    @app.post("/control/stop")
    def stop_automatic_mode():
        # TODO: Wire this state into the long-running automatic workflow loop.
        update_system_state(
            state_path,
            automatic_mode=False,
            status="stopped",
            last_action="Automatic mode stop requested from web control panel",
        )
        return redirect(url_for("index"))

    @app.route("/dashboard")
    def dashboard():
        stats = get_summary_stats(database_path)
        recent_events = list_recent_events(database_path, limit=12)
        return render_template(
            "dashboard.html",
            stats=stats,
            recent_events=recent_events,
        )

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
