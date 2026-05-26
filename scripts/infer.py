import argparse
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.control.logic import execute_action
from smart_bin.detection.detector import TrashDetector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run YOLO inference for the smart bin project.")
    parser.add_argument("--source", default=0, help="Image path, video path, folder, or camera index.")
    parser.add_argument("--config", default="configs/default.yaml", help="Path to config YAML.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    source = int(args.source) if str(args.source).isdigit() else args.source
    config = load_config(Path(args.config))
    detector = TrashDetector(
        model_path=config["model_path"],
        confidence=config.get("confidence", 0.5),
    )
    result = detector.predict(source=source, save=config.get("save_results", True))
    if result is not None:
        execute_action(result, hardware_enabled=config.get("hardware_enabled", False))


if __name__ == "__main__":
    main()
