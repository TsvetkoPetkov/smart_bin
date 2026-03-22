# Smart Bin Project

Basic Python project structure for an AI trash bin using YOLO.

## Goals

- Detect trash items with YOLO
- Prepare for camera integration
- Keep training and inference scripts separate

## Quick start

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
python scripts/infer.py --source 0
```

## Structure

- `src/smart_bin/` application package
- `configs/` runtime and model settings
- `scripts/` training and inference entry scripts
- `data/` dataset placeholders
- `models/` trained weights
- `tests/` basic tests
