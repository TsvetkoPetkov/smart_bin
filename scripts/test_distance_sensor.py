import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.hardware.distance_sensor import DistanceSensor


def main() -> None:
    config = load_config(Path("configs/default.yaml"))
    sensor_config = config["sensor"]
    sensor: DistanceSensor | None = None

    try:
        sensor = DistanceSensor(
            trigger_pin=sensor_config["trigger_pin"],
            echo_pin=sensor_config["echo_pin"],
            timeout_seconds=sensor_config.get("timeout_seconds", 0.03),
        )
        threshold_cm = sensor_config["trigger_distance_cm"]
        interval_seconds = sensor_config.get("measurement_interval_seconds", 0.2)

        while True:
            try:
                distance_cm = sensor.get_distance_cm()
                if distance_cm <= threshold_cm:
                    print(f"Distance: {distance_cm:.1f} cm | Object detected")
                else:
                    print(f"Distance: {distance_cm:.1f} cm")
            except RuntimeError as error:
                print(f"Measurement error: {error}")

            time.sleep(interval_seconds)
    except KeyboardInterrupt:
        print("Stopping distance sensor test.")
    finally:
        if sensor is not None:
            sensor.cleanup()


if __name__ == "__main__":
    main()
