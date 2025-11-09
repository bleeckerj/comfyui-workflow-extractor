# Quick Start Guide

## Installation

### For End Users
```bash
# Install with full media format support
pip install -e .
```

### For Library Integration
```bash
# Install directly from Git repository
pip install git+https://github.com/yourusername/comfyui-workflow-tools.git

# Or add to requirements.txt
echo "git+https://github.com/yourusername/comfyui-workflow-tools.git" >> requirements.txt
pip install -r requirements.txt
```

## Basic Usage

### Command Line
```bash
# Extract workflow from any ComfyUI media file
python simple_extract.py your_comfyui_file.png
python simple_extract.py your_comfyui_video.mp4
```

### As a Python Library
```python
from comfyui_workflow import WorkflowManager

# Initialize and extract
manager = WorkflowManager()
workflow = manager.extract_from_media("comfyui_output.png")

# Use the workflow data
if workflow:
    print(f"Found {len(workflow['nodes'])} nodes")
    print(f"Workflow ID: {workflow['id']}")
```

## What You Get

The extracted workflow is a complete Python dictionary containing:
- **Node definitions** with types, parameters, and connections
- **Workflow metadata** including ID, revision, node/link counts
- **Complete connectivity** information for reconstructing the workflow
- **All widget values** and custom parameters

This is identical to the JSON that ComfyUI uses internally, so you can:
- Analyze workflow structure programmatically
- Recreate workflows in ComfyUI
- Build workflow analysis tools
- Create workflow databases
- Implement workflow version control

## Supported Formats

- **Images**: PNG, WebP, JPEG, TIFF, GIF, BMP
- **Videos**: MP4, AVI, MOV, MKV, FLV, WMV

See `LIBRARY_USAGE.md` for detailed integration examples.