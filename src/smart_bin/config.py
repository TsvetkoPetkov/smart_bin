from pathlib import Path
import yaml
def load_config(config_path: str | Path) -> dict:
    """Load YAML configuration from disk."""
    path = Path(config_path)
    with path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file) or {}
