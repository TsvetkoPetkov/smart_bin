import shlex
import subprocess
import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.config import load_config
from smart_bin.control.logic import execute_action
from smart_bin.detection.detector import TrashDetector
from smart_bin.hardware.distance_sensor import DistanceSensor
from smart_bin.hardware.servo_controller import ServoController


def capture_image(camera_config: dict) -> Path:
    """Capture a single image using rpicam-still."""
    output_path = Path(camera_config["capture_output_path"])
    output_path.parent.mkdir(parents=True, exist_ok=True)

    capture_command = shlex.split(camera_config["capture_command"])
    capture_timeout_seconds = float(camera_config.get("capture_timeout_seconds", 5))
    command = [
        *capture_command,
        "--output",
        str(output_path),
        "--timeout",
        str(int(capture_timeout_seconds * 1000)),
        "--nopreview",
    ]

    subprocess.run(
        command,
        check=True,
        timeout=capture_timeout_seconds + 1.0,
    )
    return output_path


def wait_for_object_to_clear(sensor: DistanceSensor, threshold_cm: float, interval_seconds: float) -> None:
    """Block until the object has moved away from the sensor threshold."""
    print("Waiting for object to clear...")
    while True:
        try:
            distance_cm = sensor.get_distance_cm()
        except RuntimeError as error:
            print(f"Sensor measurement error while waiting for clear: {error}")
            time.sleep(interval_seconds)
            continue

        if distance_cm > threshold_cm:
            break
        time.sleep(interval_seconds)


def main() -> None:
    config = load_config(Path("configs/default.yaml"))
    sensor_config = config["sensor"]
    camera_config = config["camera"]
    routing_config = config.get("routing", {})

    sensor = DistanceSensor(
        trigger_pin=sensor_config["trigger_pin"],
        echo_pin=sensor_config["echo_pin"],
        timeout_seconds=sensor_config.get("timeout_seconds", 0.03),
    )
    detector = TrashDetector(
        model_path=config["model_path"],
        confidence=config.get("confidence", 0.5),
    )
    controller = ServoController() if config.get("hardware_enabled", False) else None

    threshold_cm = float(sensor_config["trigger_distance_cm"])
    interval_seconds = float(sensor_config.get("measurement_interval_seconds", 0.2))
    stabilization_delay_seconds = float(camera_config.get("stabilization_delay_seconds", 0.5))
    item_drop_delay_seconds = float(routing_config.get("item_drop_delay_seconds", 2.0))

    print("Waiting for object...")

    try:
        while True:
            try:
                distance_cm = sensor.get_distance_cm()
            except RuntimeError as error:
                print(f"Sensor measurement error: {error}")
                time.sleep(interval_seconds)
                continue

            if distance_cm > threshold_cm:
                time.sleep(interval_seconds)
                continue

            print(f"Object detected at {distance_cm:.1f} cm")
            time.sleep(stabilization_delay_seconds)

            print("Capturing image...")
            image_path = capture_image(camera_config)

            print("Running YOLO...")
            result = detector.predict(source=str(image_path), save=config.get("save_results", True))

            if result is not None:
                print(f"Final decision: {result}")
                print("Executing route...")
                execute_action(
                    result,
                    hardware_enabled=config.get("hardware_enabled", False),
                    controller=controller,
                    item_drop_delay_seconds=item_drop_delay_seconds,
                )
            else:
                print("Final decision: no detection")

            wait_for_object_to_clear(sensor, threshold_cm, interval_seconds)
            print("Ready for next object")
            print("Waiting for object...")
    except KeyboardInterrupt:
        print("Stopping automatic smart bin loop.")
    finally:
        sensor.cleanup()
        if controller is not None:
            controller.safe_shutdown()


if __name__ == "__main__":
    main()
