"""Servo control for the PCA9685-based smart bin mechanism."""

from contextlib import suppress

try:
    from adafruit_servokit import ServoKit
except ImportError:  # pragma: no cover - exercised only on systems without hardware deps
    ServoKit = None


class ServoController:
    """Control the bowl trap and flap servos through a PCA9685 board."""

    CHANNELS = {
        "bowl_trap": 0,
        "flap_1": 1,
        "flap_2": 2,
        "flap_3": 3,
    }

    FLAP_ANGLES = {
        "neutral": 90,
        "left": 0,
        "right": 180,
    }

    BOWL_ANGLES = {
        "closed": 0,
        "open": 180,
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

    def open_bowl_trap(self) -> None:
        """Open the dumping cup so the item can enter the flap path."""
        self._set_angle("bowl_trap", self.bowl_angles["open"])

    def close_bowl_trap(self) -> None:
        """Close the dumping cup after the item has been released."""
        self._set_angle("bowl_trap", self.bowl_angles["closed"])

    def reset_flaps(self) -> None:
        """Return all flaps to their neutral position."""
        for flap_name in ("flap_1", "flap_2", "flap_3"):
            self.set_flap_position(flap_name, "neutral")

    def safe_shutdown(self) -> None:
        """Move the mechanism to a safe state and release control signals."""
        self.reset_flaps()
        self.close_bowl_trap()
        for servo_name in self.channels:
            self._release_servo(servo_name)
