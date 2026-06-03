import sys
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SRC_DIR = PROJECT_ROOT / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from smart_bin.hardware.servo_controller import ServoController

WAIT_SECONDS = 2.0


def wait_between_moves() -> None:
    time.sleep(WAIT_SECONDS)


def move_flap(controller: ServoController, flap_name: str, position: str) -> None:
    print(f"Moving {flap_name} to {position}.")
    controller.set_flap_position(flap_name, position)
    wait_between_moves()


def main() -> None:
    controller = ServoController()

    try:
        print("Setting bowl to horizontal waiting position.")
        controller.reset_bowl()
        wait_between_moves()

        print("Tilting bowl to dump position.")
        controller.dump_bowl()
        wait_between_moves()

        print("Returning bowl to horizontal waiting position.")
        controller.reset_bowl()
        wait_between_moves()

        for flap_name, label in (
            ("right_lower_flap", "right lower flap"),
            ("left_lower_flap", "left lower flap"),
            ("upper_main_flap", "upper main flap"),
        ):
            print(f"Testing {label}.")
            move_flap(controller, flap_name, "neutral")
            move_flap(controller, flap_name, "left")
            move_flap(controller, flap_name, "right")
            move_flap(controller, flap_name, "neutral")
    finally:
        print("Running safe shutdown.")
        controller.safe_shutdown()


if __name__ == "__main__":
    main()
