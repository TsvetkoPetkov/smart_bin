from pathlib import Path
from smart_bin.config import load_config
from smart_bin.detection.detector import TrashDetector
def main() -> None:
    config = load_config(Path("configs/default.yaml"))
    detector = TrashDetector(
        model_path=config["model_path"],
        confidence=config.get("confidence", 0.5),
    )
    print(f"Loaded detector with model: {detector.model_path}")
if __name__ == "__main__":
    main()
