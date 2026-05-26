from pathlib import Path
import sys

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config


def test_load_config_reads_yaml() -> None:
    config = load_config(Path("configs/default.yaml"))
    assert config["model_path"] == "models/best.pt"
