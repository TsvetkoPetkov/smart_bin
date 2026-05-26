# Smart Bin Project: Full Implementation Details

## 1. Project Summary

This project is a smart trash bin prototype that combines:

- YOLO-based computer vision
- category mapping for recyclable waste
- a control layer that translates detection results into flap positions
- placeholder hardware actions for future servo or motor integration

At its current stage, the project can:

- load a trained YOLO model
- run inference on an image, folder, video, or camera source
- map raw detected classes into one of four final system categories
- compute the flap-routing logic for the detected category
- print the intended routing actions
- save annotated detection results to disk

The project does not yet control real hardware. The control layer is implemented as a software stub with clearly separated integration points.

## 2. Implemented End-To-End Logic

The current inference-to-action pipeline works as follows:

1. `scripts/infer.py` is executed.
2. It reads runtime settings from `configs/default.yaml`.
3. It creates a `TrashDetector` using the configured model path and confidence threshold.
4. The detector runs YOLO inference on the given source.
5. The detector inspects all returned boxes and tracks the highest-confidence detection.
6. The raw YOLO class is mapped to one of these project categories:
   - `paper`
   - `plastic`
   - `glass`
   - `other`
7. The final mapped category is returned from the detector.
8. `execute_action(category)` from `src/smart_bin/control/logic.py` is called.
9. The control layer computes the flap positions for the routing system.
10. The intended flap positions are printed.
11. The bowl trap open step is triggered as a placeholder.
12. The flap reset step is triggered as a placeholder.

If nothing is detected, the detector prints `No detections found.` and returns `None`. In that case, the control layer is not called.

## 3. Final Categories Used By The System

The entire control pipeline is currently built around four final categories:

- `paper`
- `plastic`
- `glass`
- `other`

These categories are the interface between the detection layer and the control layer.

## 4. Detection Layer

### File

- `src/smart_bin/detection/detector.py`

### Purpose

This file contains the `TrashDetector` class, which is a thin wrapper around an Ultralytics YOLO model.

### Implemented Class

#### `TrashDetector`

Responsibilities:

- load a YOLO model from a `.pt` file
- run prediction on a source
- inspect all predicted boxes
- map raw class names into system categories
- choose the highest-confidence detection as the final decision
- optionally export the model

### Implemented Mapping

The detector contains this raw-class to system-category mapping:

- `cardboard -> paper`
- `paper -> paper`
- `glass -> glass`
- `plastic -> plastic`
- `plastic bottle -> plastic`
- `plastic cup -> plastic`

If a class is not in the mapping, it falls back to:

- `other`

### Implemented Methods

#### `__init__(model_path: str, confidence: float = 0.5)`

- stores the model path
- stores the confidence threshold
- loads the YOLO model using `YOLO(model_path)`

#### `_map_class_to_category(class_name: str) -> str`

- normalizes the incoming class name
- maps it to one of the four system categories
- returns `other` for unknown classes

#### `predict(source: str | int, save: bool = True)`

Behavior:

- calls `self.model.predict(source=source, conf=self.confidence, save=save)`
- loops through every result returned by YOLO
- loops through every detected box
- reads:
  - class id
  - confidence
  - raw class name
- prints each detected raw class and its mapped category
- tracks the highest-confidence detection
- returns the mapped category of the top detection

Printed output includes:

- raw detected class
- mapped class
- confidence score
- final decision

If no boxes are found:

- prints `No detections found.`
- returns `None`

#### `export(export_format: str = "onnx")`

- exports the model using Ultralytics export
- intended for later deployment use

## 5. Control Layer

### File

- `src/smart_bin/control/logic.py`

### Purpose

This file implements the current routing logic for the physical sorting mechanism.

The current design does not map categories directly to a bin ID. Instead, it maps each final category to a route through a set of internal flaps plus a top bowl trap.

### Mechanical Model Assumed In Software

The control logic currently assumes:

- `flap_1`
- `flap_2`
- `flap_3`
- a top bowl trap

The waste item is expected to be released from the bowl trap and then directed by flap positions using gravity.

### Implemented Route Mapping

The current route table is:

#### `paper`

- `flap_1 = left`
- `flap_2 = neutral`
- `flap_3 = left`

#### `plastic`

- `flap_1 = left`
- `flap_2 = neutral`
- `flap_3 = right`

#### `glass`

- `flap_1 = right`
- `flap_2 = left`
- `flap_3 = neutral`

#### `other`

- `flap_1 = right`
- `flap_2 = right`
- `flap_3 = neutral`

### Implemented Functions

#### `category_to_route(category: str) -> dict`

- strips and lowercases the category
- returns the corresponding flap configuration
- falls back to the `other` route for unknown categories

#### `open_bowl_trap() -> None`

Current behavior:

- prints `TODO: Open the top bowl trap.`

This is a placeholder for the future actuator command that will release the item into the routing system.

#### `reset_flaps() -> None`

Current behavior:

- prints `TODO: Set flap_1, flap_2, and flap_3 to neutral/horizontal.`

This is a placeholder for returning the mechanism to its idle state after a sorting cycle.

#### `execute_action(category: str) -> None`

Current behavior:

- computes the route using `category_to_route(category)`
- prints the category being routed
- prints the requested positions for all three flaps
- prints `TODO: Move flaps to the requested positions.`
- calls `open_bowl_trap()`
- calls `reset_flaps()`

This function is the main integration point between software inference and future hardware control.

## 6. Inference Script

### File

- `scripts/infer.py`

### Purpose

This is the main runtime entry point for detection and control.

### Implemented Logic

- adds `src/` to `sys.path`
- imports:
  - config loader
  - control action executor
  - YOLO detector wrapper
- parses command-line arguments
- loads the YAML config
- creates the detector
- runs prediction
- if a category is returned, forwards it to the control layer

### Supported Arguments

#### `--source`

Default:

- `0`

Meaning:

- image path
- video path
- folder path
- or camera index

The script converts digit-only input to `int`, so `0` becomes camera index `0`.

#### `--config`

Default:

- `configs/default.yaml`

Meaning:

- path to the YAML runtime configuration file

### Current Behavior

When a detection exists:

- YOLO predicts
- the final category is returned
- `execute_action(result)` runs

When no detection exists:

- detector returns `None`
- no control action is executed

## 7. Training Script

### File

- `scripts/train.py`

### Purpose

This script provides a simple training entry point using Ultralytics YOLO.

### Implemented Arguments

#### `--model`

Default:

- `yolov8n.pt`

Meaning:

- the base YOLO checkpoint used to start training

#### `--data`

Required:

- yes

Meaning:

- path to the dataset YAML file used by YOLO training

#### `--epochs`

Default:

- `50`

Meaning:

- number of training epochs

#### `--imgsz`

Default:

- `640`

Meaning:

- training image size

### Implemented Logic

- parse command-line arguments
- create `YOLO(args.model)`
- run `model.train(...)`

## 8. Configuration Layer

### Files

- `src/smart_bin/config.py`
- `configs/default.yaml`

### `src/smart_bin/config.py`

Implements:

- `load_config(config_path: str | Path) -> dict`

Behavior:

- converts the input to `Path`
- opens the YAML file using UTF-8 encoding
- loads it with `yaml.safe_load`
- returns an empty dict if the YAML file is empty

### `configs/default.yaml`

Current contents:

- `model_path: "models/best.pt"`
- `confidence: 0.5`
- `device: "cpu"`
- `save_results: true`
- `output_dir: "runs/detect"`

### Notes About Current Config Use

Currently:

- `model_path` is used
- `confidence` is used
- `save_results` is used

Currently present but not actively used inside the Python logic:

- `device`
- `output_dir`

The script relies on Ultralytics defaults for some output handling rather than explicitly wiring `output_dir` into prediction calls.

## 9. Bootstrap Entry Point

### File

- `src/smart_bin/main.py`

### Purpose

This is a minimal package-level bootstrap script.

### Current Logic

- loads `configs/default.yaml`
- creates a `TrashDetector`
- prints the loaded model path

It does not:

- run prediction
- call the control layer
- open a camera

It currently serves more as a basic initialization check than as a full application runtime.

## 10. Hardware Placeholder

### File

- `src/smart_bin/hardware/camera.py`

### Implemented Class

#### `CameraManager`

Current behavior:

- stores a `device_index`
- defines an `open()` method
- `open()` raises `NotImplementedError`

This means camera handling is planned but not implemented yet.

## 11. Tests

### File

- `tests/test_config.py`

### Current Test Logic

The test:

- adds `src/` to `sys.path`
- imports `load_config`
- loads `configs/default.yaml`
- asserts:
  - `config["model_path"] == "yolov8n.pt"`

### Important Current Mismatch

This test is out of sync with the actual config file.

Current config:

- `model_path: "models/best.pt"`

Current test expects:

- `"yolov8n.pt"`

So in the project's present state, this test should fail unless the config or test is updated.

## 12. Python Package Structure

### Root package

- `src/smart_bin/__init__.py`
  - package marker

### Control package

- `src/smart_bin/control/__init__.py`
  - marks the control module package

### Detection package

- `src/smart_bin/detection/__init__.py`
  - marks the detection module package

### Hardware package

- `src/smart_bin/hardware/__init__.py`
  - marks the hardware module package

### Utils package

- `src/smart_bin/utils/__init__.py`
  - placeholder utility package

At the moment, the main implemented logic lives in:

- `config.py`
- `detection/detector.py`
- `control/logic.py`
- `scripts/infer.py`
- `scripts/train.py`

## 13. Current Project Files

The main project files currently present are:

- `.gitignore`
- `README.md`
- `PROJECT_OVERVIEW.md`
- `IMPLEMENTATION_DETAILS.md`
- `pyproject.toml`
- `requirements.txt`
- `configs/default.yaml`
- `scripts/infer.py`
- `scripts/train.py`
- `src/smart_bin/__init__.py`
- `src/smart_bin/config.py`
- `src/smart_bin/main.py`
- `src/smart_bin/control/__init__.py`
- `src/smart_bin/control/logic.py`
- `src/smart_bin/detection/__init__.py`
- `src/smart_bin/detection/detector.py`
- `src/smart_bin/hardware/__init__.py`
- `src/smart_bin/hardware/camera.py`
- `src/smart_bin/utils/__init__.py`
- `tests/test_config.py`
- `models/best.pt`
- `test.jpg`

## 14. Dependencies

### `requirements.txt`

Current dependencies:

- `ultralytics>=8.3.0`
- `opencv-python>=4.10.0`
- `pyyaml>=6.0.2`
- `pytest>=8.3.0`

### `pyproject.toml`

Project metadata:

- package name: `smart-bin-project`
- version: `0.1.0`
- Python requirement: `>=3.10`

Build system:

- `setuptools>=68`
- `wheel`

The package is configured to load Python modules from:

- `src/`

## 15. Saved Outputs And Local Files

### Annotated inference results

The project saves YOLO prediction outputs into:

- `runs/detect/`

### Ultralytics local config/cache

The project has used:

- `Ultralytics/`

This directory is ignored in git.

### Virtual environment

The local virtual environment:

- `.venv/`

This directory is also ignored in git.

## 16. Git Ignore Rules

The current `.gitignore` excludes:

- `.venv/`
- `__pycache__/`
- `*.pyc`
- `*.pyo`
- `*.pyd`
- `.pytest_cache/`
- `.mypy_cache/`
- `.ruff_cache/`
- `data/raw/`
- `data/processed/`
- `*.log`
- `runs/`
- `Ultralytics/`

This means generated outputs, caches, and local environment files are intentionally not tracked.

## 17. Example Runtime Behavior Observed

In the current project state, an example successful inference flow is:

1. run `scripts/infer.py`
2. detect an object such as `glass`
3. map it to `glass`
4. compute route:
   - `flap_1 = right`
   - `flap_2 = left`
   - `flap_3 = neutral`
5. print the routing plan
6. print the bowl trap placeholder action
7. print the flap reset placeholder action

This confirms that the project already supports a complete software decision path from detection to routing logic.

## 18. Current Limitations

The following parts are not fully implemented yet:

- no real servo or motor control
- no actual GPIO or microcontroller integration
- no implemented camera capture workflow
- no timing coordination between flap motion and trap release
- `device` from config is not actively passed into the detector
- `output_dir` from config is not explicitly used by the prediction call
- the test suite contains at least one config mismatch

## 19. Current Architecture Quality

The current architecture is cleanly separated into layers:

- detection layer
- control layer
- configuration layer
- entry scripts
- future hardware layer

This is a good base for extending the system because:

- detector logic is isolated from hardware logic
- routing logic is isolated from model inference
- training and inference are separated
- hardware stubs already define where integration should happen

## 20. Recommended Next Implementation Steps

The most direct next steps are:

1. update the failing config test to match the real model path or change the config intentionally
2. replace flap print statements with actual hardware commands
3. add actuator timing and state handling
4. define the physical meaning of `left`, `right`, and `neutral` in terms of servo angles
5. implement the bowl trap actuator logic
6. wire `device` and `output_dir` from config into the runtime code
7. add tests for:
   - category mapping
   - flap routing
   - control sequence behavior
8. implement live camera acquisition with `CameraManager`

## 21. One-Sentence Current State

Right now, the project is a working software prototype that detects trash with YOLO, converts the result into one of four categories, and computes a flap-based sorting route with placeholder actions ready for future hardware integration.
