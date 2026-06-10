from ultralytics import YOLO


class TrashDetector:
    """Thin wrapper around an Ultralytics YOLO model."""

    CLASS_CATEGORY_MAP = {
        "food_waste": "other",
        "glass": "glass",
        "paper": "paper",
        "plastic_metal": "plastic_metal",
    }

    def __init__(self, model_path: str, confidence: float = 0.5) -> None:
        self.model_path = model_path
        self.confidence = confidence
        self.model = YOLO(model_path)

    def _map_class_to_category(self, class_name: str) -> str:
        """Map a model class name to one of the hardware-facing categories."""
        return self.CLASS_CATEGORY_MAP.get(class_name.strip().lower(), "other")

    def predict_details(self, source: str | int, save: bool = True) -> dict[str, str | float] | None:
        """Run inference and return details for the top detection."""
        results = self.model.predict(source=source, conf=self.confidence, save=save)

        top_raw_class = None
        top_confidence = -1.0

        for result in results:
            names = result.names
            boxes = getattr(result, "boxes", None)
            if boxes is None:
                continue

            for box in boxes:
                class_id = int(box.cls.item())
                confidence = float(box.conf.item())
                raw_class = names[class_id]
                mapped_class = self._map_class_to_category(raw_class)

                print(
                    f"Detected raw class: {raw_class} | "
                    f"Mapped class: {mapped_class} | "
                    f"Confidence: {confidence:.2f}"
                )

                if confidence > top_confidence:
                    top_confidence = confidence
                    top_raw_class = raw_class

        if top_raw_class is None:
            print("No detections found.")
            return None

        final_category = self._map_class_to_category(top_raw_class)
        print(f"Final decision: {top_raw_class} -> {final_category}")
        return {
            "raw_class": top_raw_class,
            "final_category": final_category,
            "confidence": top_confidence,
        }

    def predict(self, source: str | int, save: bool = True):
        """Run inference and return the mapped category for the top detection."""
        details = self.predict_details(source=source, save=save)
        if details is None:
            return None
        return details["final_category"]

    def export(self, export_format: str = "onnx"):
        """Export the loaded model for deployment."""
        return self.model.export(format=export_format)
