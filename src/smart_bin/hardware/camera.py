class CameraManager:
    """Placeholder camera interface for future sensor integration."""
    def __init__(self, device_index: int = 0) -> None:
        self.device_index = device_index
    def open(self) -> None:
        """Open the camera device."""
        raise NotImplementedError("Camera integration is not implemented yet.")
