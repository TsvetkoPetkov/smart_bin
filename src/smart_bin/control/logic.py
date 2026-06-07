"""Control logic for routing detected trash categories through the flap mechanism."""

import time

from smart_bin.hardware.servo_controller import ServoController

ROUTE_MAPPING = {
    # TODO: Verify upper_main_flap left/right orientation on hardware.
    # If the left and right halves are mirrored physically, swap upper_main_flap
    # directions for all four routes after the first real servo test.
    #
    # TODO: Verify lower flap left/right orientation on hardware.
    # If either lower flap is mounted in reverse, swap left/right for that flap's
    # two destinations after the first real hardware routing test.
    "plastic_metal": {
        "upper_main_flap": "left",
        "left_lower_flap": "left",
        "right_lower_flap": "neutral",
    },
    "glass": {
        "upper_main_flap": "left",
        "left_lower_flap": "right",
        "right_lower_flap": "neutral",
    },
    "paper": {
        "upper_main_flap": "right",
        "left_lower_flap": "neutral",
        "right_lower_flap": "left",
    },
    "other": {
        "upper_main_flap": "right",
        "left_lower_flap": "neutral",
        "right_lower_flap": "right",
    },
}

FLAP_SETTLE_DELAY_SECONDS = 0.7
ITEM_DROP_DELAY_SECONDS = 1.2
BOWL_RESET_DELAY_SECONDS = 0.5


def category_to_route(category: str) -> dict[str, str]:
    """Map a detected category to flap positions for the gravity routing system."""
    normalized_category = category.strip().lower()
    return ROUTE_MAPPING.get(normalized_category, ROUTE_MAPPING["other"])


def _print_route(route: dict[str, str]) -> None:
    print(
        "Flap positions: "
        f"upper_main_flap={route['upper_main_flap']}, "
        f"left_lower_flap={route['left_lower_flap']}, "
        f"right_lower_flap={route['right_lower_flap']}"
    )
    print("Dumping bowl sequence: dumping_bowl=horizontal -> dump -> horizontal")


def reset_flaps(controller: ServoController | None = None) -> None:
    """Return all flaps to their neutral position after a sorting cycle."""
    if controller is None:
        print("Resetting flaps to neutral.")
        return
    controller.reset_flaps()


def dump_bowl(controller: ServoController | None = None) -> None:
    """Tilt the bowl into the dump position to release the item into the flap path."""
    if controller is None:
        print("Tilting the bowl to the dump position.")
        return
    controller.dump_bowl()


def reset_bowl(controller: ServoController | None = None) -> None:
    """Return the bowl to its horizontal waiting position after the item is released."""
    if controller is None:
        print("Returning the bowl to the horizontal position.")
        return
    controller.reset_bowl()


def execute_action(
    category: str,
    hardware_enabled: bool = False,
    controller: ServoController | None = None,
    item_drop_delay_seconds: float = ITEM_DROP_DELAY_SECONDS,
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
        dump_bowl()
        print(f"Wait {item_drop_delay_seconds:.1f}s for item drop.")
        reset_bowl()
        print(f"Wait {BOWL_RESET_DELAY_SECONDS:.1f}s after bowl reset.")
        reset_flaps()
        return

    try:
        active_controller.set_route(route)
        time.sleep(FLAP_SETTLE_DELAY_SECONDS)
        active_controller.dump_bowl()
        time.sleep(item_drop_delay_seconds)
        active_controller.reset_bowl()
        time.sleep(BOWL_RESET_DELAY_SECONDS)
        active_controller.reset_flaps()
    except Exception:
        active_controller.safe_shutdown()
        raise
