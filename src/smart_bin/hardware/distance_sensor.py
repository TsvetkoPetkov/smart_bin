"""HC-SR04 ultrasonic distance sensor support for Raspberry Pi."""

import time

try:
    import RPi.GPIO as GPIO
except ImportError:  # pragma: no cover - exercised only on non-Raspberry Pi systems
    GPIO = None


class DistanceSensor:
    """Measure distance using an HC-SR04 ultrasonic sensor in BCM pin mode."""

    DEFAULT_MEASUREMENT_RETRIES = 3

    def __init__(
        self,
        trigger_pin: int,
        echo_pin: int,
        timeout_seconds: float = 0.03,
        speed_of_sound_cm_s: float = 34300.0,
    ) -> None:
        if GPIO is None:
            raise RuntimeError(
                "RPi.GPIO is not installed. Install it on the Raspberry Pi before using the distance sensor."
            )

        self.trigger_pin = trigger_pin
        self.echo_pin = echo_pin
        self.timeout_seconds = timeout_seconds
        self.speed_of_sound_cm_s = speed_of_sound_cm_s
        self._initialized = False

        try:
            GPIO.setwarnings(False)
            GPIO.setmode(GPIO.BCM)
            GPIO.setup(self.trigger_pin, GPIO.OUT)
            GPIO.setup(self.echo_pin, GPIO.IN)
            GPIO.output(self.trigger_pin, False)
            time.sleep(0.05)
            self._initialized = True
        except Exception:
            self.cleanup()
            raise

    def _send_trigger_pulse(self) -> None:
        GPIO.output(self.trigger_pin, False)
        time.sleep(0.000002)
        GPIO.output(self.trigger_pin, True)
        time.sleep(0.00001)
        GPIO.output(self.trigger_pin, False)

    def _measure_pulse_duration(self) -> float:
        self._send_trigger_pulse()

        wait_start = time.perf_counter()
        while GPIO.input(self.echo_pin) == 0:
            if time.perf_counter() - wait_start > self.timeout_seconds:
                raise TimeoutError("Timed out waiting for the echo pulse to start.")
        pulse_start = time.perf_counter()

        while GPIO.input(self.echo_pin) == 1:
            if time.perf_counter() - pulse_start > self.timeout_seconds:
                raise TimeoutError("Timed out waiting for the echo pulse to end.")
        pulse_end = time.perf_counter()

        return pulse_end - pulse_start

    def get_distance_cm(self) -> float:
        """Return the measured distance in centimeters."""
        last_error: Exception | None = None

        for _ in range(self.DEFAULT_MEASUREMENT_RETRIES):
            try:
                duration_seconds = self._measure_pulse_duration()
                return (duration_seconds * self.speed_of_sound_cm_s) / 2.0
            except TimeoutError as error:
                last_error = error
                time.sleep(0.01)

        raise RuntimeError(
            "Distance measurement failed after repeated timeouts."
        ) from last_error

    def is_object_detected(self, threshold_cm: float) -> bool:
        """Return True when an object is within the configured threshold."""
        return self.get_distance_cm() <= threshold_cm

    def cleanup(self) -> None:
        """Release GPIO resources used by the sensor."""
        if GPIO is not None and getattr(self, "_initialized", False):
            GPIO.cleanup((self.trigger_pin, self.echo_pin))
            self._initialized = False
