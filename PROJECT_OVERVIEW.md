# Project Overview

## Purpose

This project is a smart trash bin prototype that combines computer vision with a mechanical routing system. A YOLO model detects the trash item, maps it into a simplified category, and then the control layer decides how the internal flaps should move so the item falls into the correct container.

## What The Project Does Now

- Loads a trained YOLO model from `models/best.pt`
- Runs inference on an image, folder, video, or camera source
- Maps raw detection classes into four system categories:
  - `paper`
  - `plastic`
  - `glass`
  - `other`
- Sends the final category into a control layer
- Computes flap positions for a gravity-based sorting path
- Prints the routing sequence as a placeholder for future hardware control
- Saves annotated inference results in `runs/detect/`

## End-To-End Flow

1. `scripts/infer.py` reads runtime settings from `configs/default.yaml`.
2. It creates a `TrashDetector` from `src/smart_bin/detection/detector.py`.
3. The detector runs YOLO inference on the selected source.
4. The highest-confidence detection is mapped to one of the project categories.
5. `execute_action()` from `src/smart_bin/control/logic.py` is called.
6. The control layer computes flap positions.
7. The bowl trap is opened so the item can drop into the routing system.
8. The flaps are reset after the sorting cycle.

## Detection Logic

The detection layer is implemented in `src/smart_bin/detection/detector.py`.

Its responsibilities are:

- load the YOLO model
- run prediction
- inspect detected boxes and confidence scores
- map raw class names into simplified system categories
- return one final category for the control layer

The current raw-to-system mapping is:

- `cardboard -> paper`
- `paper -> paper`
- `glass -> glass`
- `plastic -> plastic`
- `plastic bottle -> plastic`
- `plastic cup -> plastic`
- any unknown class -> `other`

This module is intentionally kept separate from hardware behavior.

## Flap Control Logic

The control layer is implemented in `src/smart_bin/control/logic.py`.

Instead of directly mapping a category to a bin number, the current design maps a category to a flap route. The routing system uses three flaps and a top bowl trap.

### Flap Routing Table

- `paper`
  - `flap_1 = left`
  - `flap_2 = neutral`
  - `flap_3 = left`
- `plastic`
  - `flap_1 = left`
  - `flap_2 = neutral`
  - `flap_3 = right`
- `glass`
  - `flap_1 = right`
  - `flap_2 = left`
  - `flap_3 = neutral`
- `other`
  - `flap_1 = right`
  - `flap_2 = right`
  - `flap_3 = neutral`

### Current Control Sequence

For each detected item, the control logic does the following:

1. Prints the final category.
2. Prints the target positions for `flap_1`, `flap_2`, and `flap_3`.
3. Placeholder step: move the flaps into those positions.
4. Opens the top bowl trap so the item can fall through the system.
5. Resets the flaps after the item has been routed.

### Current Hardware Placeholders

The following functions are already present and mark the future hardware integration points:

- `category_to_route(category: str) -> dict`
- `execute_action(category: str) -> None`
- `open_bowl_trap() -> None`
- `reset_flaps() -> None`

At the moment these functions print the intended actions. Later they can be connected to servos, motors, GPIO pins, or a microcontroller interface.

## Main Files

- `scripts/infer.py`
  Runs inference and immediately hands the result to the control layer.

- `scripts/train.py`
  Starts YOLO training using a dataset YAML file and training parameters.

- `src/smart_bin/detection/detector.py`
  Contains the YOLO wrapper and category mapping logic.

- `src/smart_bin/control/logic.py`
  Contains the flap-routing and action-execution logic.

- `src/smart_bin/config.py`
  Loads YAML configuration from disk.

- `configs/default.yaml`
  Defines the default model path, confidence threshold, device, and output behavior.

- `src/smart_bin/main.py`
  Minimal bootstrap that loads the configured detector.

## Current Configuration

The default runtime configuration is:

- `model_path: models/best.pt`
- `confidence: 0.5`
- `device: cpu`
- `save_results: true`
- `output_dir: runs/detect`

## Project Structure

```text
smart_bin_project/
|-- configs/
|-- data/
|-- models/
|-- runs/
|-- scripts/
|   |-- infer.py
|   `-- train.py
|-- src/
|   `-- smart_bin/
|       |-- config.py
|       |-- main.py
|       |-- control/
|       |   `-- logic.py
|       |-- detection/
|       |   `-- detector.py
|       |-- hardware/
|       `-- utils/
|-- tests/
|-- README.md
`-- PROJECT_OVERVIEW.md
```

## Architecture Notes

- The detector does not contain hardware logic.
- The control layer does not perform object detection.
- The current design is modular enough to swap placeholder print statements for real actuator commands later.
- The flap system is modeled as a routing mechanism rather than a direct bin-selection mechanism, which matches the physical idea of gravity-based sorting.

## Suggested Next Steps

- Replace flap print statements with real servo or motor commands
- Add timing or state control between flap movement, bowl release, and reset
- Add tests for `category_to_route()`
- Add integration tests from detection result to control action
- Add a live camera pipeline for continuous operation
