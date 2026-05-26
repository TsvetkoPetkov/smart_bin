from ultralytics import YOLO


class TrashDetector:
    """Thin wrapper around an Ultralytics YOLO model."""

    CLASS_CATEGORY_MAP = {
        "cardboard": "paper",
        "paper": "paper",
        "glass": "glass",
        "glass bottle": "glass",
        "plastic": "plastic_metal",
        "plastic bottle": "plastic_metal",
        "plastic cup": "plastic_metal",
        "metal": "plastic_metal",
        "can": "plastic_metal", 
        "aluminium wrap": "plastic_metal",
        "aluminum wrap": "plastic_metal",
    }

    def __init__(self, model_path: str, confidence: float = 0.5) -> None:
        self.model_path = model_path
        self.confidence = confidence
        self.model = YOLO(model_path)

    def _map_class_to_category(self, class_name: str) -> str:
        """Map a model class name to one of the hardware-facing categories."""
        return self.CLASS_CATEGORY_MAP.get(class_name.strip().lower(), "other")

    def predict(self, source: str | int, save: bool = True):
        """Run inference and return the mapped category for the top detection."""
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
        return final_category

    def export(self, export_format: str = "onnx"):
        """Export the loaded model for deployment."""
        return self.model.export(format=export_format)
