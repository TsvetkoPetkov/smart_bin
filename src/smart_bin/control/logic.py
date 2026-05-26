"""Control logic for routing detected trash categories through the flap mechanism."""

import time

from smart_bin.hardware.servo_controller import ServoController

ROUTE_MAPPING = {
    "paper": {"flap_1": "left", "flap_2": "neutral", "flap_3": "left"},
    "plastic_metal": {"flap_1": "left", "flap_2": "neutral", "flap_3": "right"},
    "glass": {"flap_1": "right", "flap_2": "left", "flap_3": "neutral"},
    "other": {"flap_1": "right", "flap_2": "right", "flap_3": "neutral"},
}

FLAP_SETTLE_DELAY_SECONDS = 0.7
ITEM_DROP_DELAY_SECONDS = 1.2
BOWL_CLOSE_DELAY_SECONDS = 0.5


def category_to_route(category: str) -> dict[str, str]:
    """Map a detected category to flap positions for the gravity routing system."""
    normalized_category = category.strip().lower()
    return ROUTE_MAPPING.get(normalized_category, ROUTE_MAPPING["other"])


def _print_route(route: dict[str, str]) -> None:
    print(
        "Flap positions: "
        f"flap_1={route['flap_1']}, "
        f"flap_2={route['flap_2']}, "
        f"flap_3={route['flap_3']}"
    )


def reset_flaps(controller: ServoController | None = None) -> None:
    """Return all flaps to their neutral position after a sorting cycle."""
    if controller is None:
        print("Resetting flaps to neutral.")
        return
    controller.reset_flaps()


def open_bowl_trap(controller: ServoController | None = None) -> None:
    """Open the top bowl trap to release the item into the flap system."""
    if controller is None:
        print("Opening the top bowl trap.")
        return
    controller.open_bowl_trap()


def close_bowl_trap(controller: ServoController | None = None) -> None:
    """Close the top bowl trap after the item has been released."""
    if controller is None:
        print("Closing the top bowl trap.")
        return
    controller.close_bowl_trap()


def execute_action(
    category: str,
    hardware_enabled: bool = False,
    controller: ServoController | None = None,
) -> None:
    """Execute the routing sequence for the detected category."""
    route = category_to_route(category)
    print(f"Routing category: {category}")
    _print_route(route)

    active_controller = controller
    if hardware_enabled and active_controller is None:
        active_controller = ServoController()

    if active_controller is None:
        print("Simulation mode: preparing flap route.")
        print("Move flaps to the requested positions.")
        print(f"Wait {FLAP_SETTLE_DELAY_SECONDS:.1f}s for flaps to settle.")
        open_bowl_trap()
        print(f"Wait {ITEM_DROP_DELAY_SECONDS:.1f}s for item drop.")
        close_bowl_trap()
        print(f"Wait {BOWL_CLOSE_DELAY_SECONDS:.1f}s after bowl closure.")
        reset_flaps()
        return

    try:
        active_controller.set_route(route)
        time.sleep(FLAP_SETTLE_DELAY_SECONDS)
        active_controller.open_bowl_trap()
        time.sleep(ITEM_DROP_DELAY_SECONDS)
        active_controller.close_bowl_trap()
        time.sleep(BOWL_CLOSE_DELAY_SECONDS)
        active_controller.reset_flaps()
    except Exception:
        active_controller.safe_shutdown()
        raise
