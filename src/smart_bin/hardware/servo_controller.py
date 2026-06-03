"""Servo control for the PCA9685-based smart bin mechanism."""

from contextlib import suppress

try:
    from adafruit_servokit import ServoKit
except ImportError:  # pragma: no cover - exercised only on systems without hardware deps
    ServoKit = None


class ServoController:
    """Control the tilting bowl and routing flaps through a PCA9685 board."""

    CHANNELS = {
        "right_lower_flap": 0,
        "left_lower_flap": 1,
        "upper_main_flap": 2,
        "dumping_bowl": 3,
    }

    FLAP_ANGLES = {
        "neutral": 90,
        "left": 10,
        "right": 160,
    }

    BOWL_ANGLES = {
        "horizontal": 50,
        "dump": 20,
    }

    def __init__(
        self,
        channels: dict[str, int] | None = None,
        flap_angles: dict[str, int] | None = None,
        bowl_angles: dict[str, int] | None = None,
    ) -> None:
        if ServoKit is None:
            raise RuntimeError(
                "adafruit-circuitpython-servokit is not installed. "
                "Install it before enabling hardware control."
            )

        self.channels = dict(self.CHANNELS if channels is None else channels)
        self.flap_angles = dict(self.FLAP_ANGLES if flap_angles is None else flap_angles)
        self.bowl_angles = dict(self.BOWL_ANGLES if bowl_angles is None else bowl_angles)
        self.kit = ServoKit(channels=16)

    def _set_angle(self, servo_name: str, angle: int) -> None:
        channel = self.channels[servo_name]
        self.kit.servo[channel].angle = angle

    def _release_servo(self, servo_name: str) -> None:
        channel = self.channels[servo_name]
        with suppress(Exception):
            self.kit.servo[channel].angle = None

    def set_flap_position(self, flap_name: str, position: str) -> None:
        """Move one flap to a named position."""
        angle = self.flap_angles[position]
        self._set_angle(flap_name, angle)

    def set_route(self, route: dict[str, str]) -> None:
        """Move all flaps required by a route."""
        for flap_name, position in route.items():
            self.set_flap_position(flap_name, position)

    def dump_bowl(self) -> None:
        """Tilt the bowl into its dump position to release the item."""
        self._set_angle("dumping_bowl", self.bowl_angles["dump"])

    def reset_bowl(self) -> None:
        """Return the bowl to its horizontal waiting position."""
        self._set_angle("dumping_bowl", self.bowl_angles["horizontal"])

    def reset_flaps(self) -> None:
        """Return all flaps to their neutral position."""
        for flap_name in ("right_lower_flap", "left_lower_flap", "upper_main_flap"):
            self.set_flap_position(flap_name, "neutral")

    def safe_shutdown(self) -> None:
        """Move the mechanism to a safe state and release control signals."""
        self.reset_flaps()
        self.reset_bowl()
        for servo_name in self.channels:
            self._release_servo(servo_name)
