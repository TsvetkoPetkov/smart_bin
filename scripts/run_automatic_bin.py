import shlex
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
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
from smart_bin.storage.stats_db import initialize_database, record_sorting_event
from smart_bin.storage.system_state import ensure_state_file, update_system_state


def capture_image(camera_config: dict) -> Path:
    """Capture a single image using rpicam-still and preserve it for later inspection."""
    latest_output_path = Path(camera_config["capture_output_path"])
    capture_dir = latest_output_path.parent
    capture_dir.mkdir(parents=True, exist_ok=True)

    timestamp_label = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_path = capture_dir / f"auto_{timestamp_label}.jpg"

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

    try:
        if output_path != latest_output_path:
            shutil.copy2(output_path, latest_output_path)
    except OSError as error:
        print(f"Warning: failed to update latest capture image: {error}")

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


def event_timestamp() -> str:
    """Return a consistent timestamp string for logged sorting events."""
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def main() -> None:
    config = load_config(Path("configs/default.yaml"))
    sensor_config = config["sensor"]
    camera_config = config["camera"]
    routing_config = config.get("routing", {})
    database_path = PROJECT_ROOT / config.get("database", {}).get("path", "data/smart_bin_stats.db")
    state_path = PROJECT_ROOT / config.get("system_state", {}).get("path", "data/system_state.json")

    initialize_database(database_path)
    ensure_state_file(state_path)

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
    pre_capture_delay_seconds = float(camera_config.get("pre_capture_delay_seconds", 1.5))
    stabilization_delay_seconds = float(camera_config.get("stabilization_delay_seconds", 0.5))
    item_drop_delay_seconds = float(routing_config.get("item_drop_delay_seconds", 2.0))

    update_system_state(
        state_path,
        automatic_mode=True,
        status="running",
        last_action="Automatic workflow started",
    )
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
            update_system_state(
                state_path,
                automatic_mode=True,
                status="processing",
                last_action=f"Object detected at {distance_cm:.1f} cm",
            )

            print(f"Waiting {pre_capture_delay_seconds:.1f}s before capture so the item can settle.")
            time.sleep(pre_capture_delay_seconds)

            print(f"Applying camera stabilization delay: {stabilization_delay_seconds:.1f}s")
            time.sleep(stabilization_delay_seconds)

            print("Capturing image...")
            try:
                image_path = capture_image(camera_config)
            except (OSError, subprocess.SubprocessError) as error:
                print(f"Capture failed: {error}")
                update_system_state(
                    state_path,
                    automatic_mode=True,
                    status="running",
                    last_action=f"Capture failed: {error}",
                )
                wait_for_object_to_clear(sensor, threshold_cm, interval_seconds)
                print("Ready for next object")
                print("Waiting for object...")
                continue

            print(f"Using image for inference: {image_path}")
            update_system_state(
                state_path,
                automatic_mode=True,
                status="capturing",
                last_action=f"Captured image: {image_path.name}",
            )

            print("Running YOLO...")
            detection = detector.predict_details(source=str(image_path), save=config.get("save_results", True))

            if detection is not None:
                final_category = str(detection["final_category"])
                raw_class = str(detection["raw_class"])
                confidence = float(detection["confidence"])
                warning_message = None
                if raw_class.strip().lower() == "food_waste":
                    warning_message = (
                        "Food waste detected. This item is not suitable for the recyclable "
                        "compartments and was routed to Other."
                    )
                print(f"Final decision: {final_category}")
                print("Executing route...")

                routed_successfully = False
                try:
                    execute_action(
                        final_category,
                        hardware_enabled=config.get("hardware_enabled", False),
                        controller=controller,
                        item_drop_delay_seconds=item_drop_delay_seconds,
                    )
                    routed_successfully = True
                    update_system_state(
                        state_path,
                        automatic_mode=True,
                        status="running",
                        last_detected_class=raw_class,
                        last_final_category=final_category,
                        last_confidence=confidence,
                        last_warning=warning_message,
                        last_action=f"Sorted item to {final_category}",
                    )
                finally:
                    record_sorting_event(
                        database_path,
                        timestamp=event_timestamp(),
                        raw_yolo_class=raw_class,
                        final_category=final_category,
                        confidence=confidence,
                        routed_successfully=routed_successfully,
                        image_path=str(image_path),
                    )
            else:
                print("Final decision: no detection")
                update_system_state(
                    state_path,
                    automatic_mode=True,
                    status="running",
                    last_detected_class=None,
                    last_final_category=None,
                    last_confidence=None,
                    last_warning=None,
                    last_action="No detection for captured image",
                )

            # TODO: Also honor automatic_mode from system_state.json to stop the loop remotely.
            wait_for_object_to_clear(sensor, threshold_cm, interval_seconds)
            print("Ready for next object")
            print("Waiting for object...")
    except KeyboardInterrupt:
        print("Stopping automatic smart bin loop.")
    finally:
        update_system_state(
            state_path,
            automatic_mode=False,
            status="stopped",
            last_action="Automatic workflow stopped",
        )
        sensor.cleanup()
        if controller is not None:
            controller.safe_shutdown()


if __name__ == "__main__":
    main()
