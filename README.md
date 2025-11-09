# ComfyUI Workflow Tools

Tools for extracting, managing, and saving ComfyUI workflows from images and JSON files.

## Features

- 📸 Extract workflow data from ComfyUI-generated media files
- 🎨 Support for image formats: PNG, WebP, JPEG, TIFF, GIF, BMP
- 🎬 Support for video formats: MP4, AVI, MOV, MKV, FLV, WMV
- 💾 Save workflows as standalone JSON files
- 🔄 Load and reuse saved workflows
- 📊 Get workflow metadata and information
- 🔧 No ComfyUI runtime dependencies required

## Installation

### From Source (Development)

```bash
git clone https://github.com/bleeckerj/comfyui-workflow-tools.git
cd comfyui-workflow-tools
pip install -e .
```

### For Development with Tools

```bash
pip install -e ".[dev]"
```

## Usage

### Basic Example

```python
from comfyui_workflow import WorkflowManager

# Initialize manager
manager = WorkflowManager()

# Extract workflow from any supported media file
workflow = manager.extract_from_media("output.png")  # or .webp, .jpg, .tiff, etc.

# Save workflow to JSON
manager.save_workflow(workflow, "workflows/my_workflow.json")

# Load workflow from JSON
loaded_workflow = manager.load_workflow("workflows/my_workflow.json")

# Get workflow information
info = manager.get_workflow_info(workflow)
print(f"Nodes: {info['node_count']}")
```

### Batch Processing

```python
from comfyui_workflow import WorkflowManager
from pathlib import Path

manager = WorkflowManager()

# Process all supported media files in a directory
supported_formats = ["*.png", "*.webp", "*.jpg", "*.jpeg", "*.tiff", "*.gif", "*.bmp"]
for pattern in supported_formats:
    for media_path in Path("images").glob(pattern):
        try:
            workflow = manager.extract_from_media(media_path)
            output_path = f"workflows/{media_path.stem}.json"
            manager.save_workflow(workflow, output_path)
            print(f"✓ Extracted: {media_path.name}")
        except ValueError as e:
            print(f"✗ Skipped {media_path.name}: No workflow data")
```

### Advanced Usage

```python
from comfyui_workflow import WorkflowReader, WorkflowWriter

# Use components separately
reader = WorkflowReader()
writer = WorkflowWriter()

# Extract and get info from any supported format
workflow = reader.extract_from_media("image.webp")  # Works with PNG, WebP, JPEG, etc.
info = reader.get_workflow_info({'prompt': workflow})

# Save in different formats
writer.save_workflow(workflow, "pretty.json", indent=2)
writer.save_workflow_compact(workflow, "compact.json")
```

## API Reference

### WorkflowManager

Main interface for workflow operations.

#### Methods

- `extract_from_media(media_path: str | Path) -> dict`: Extract workflow from media file
- `extract_from_image(image_path: str | Path) -> dict`: Legacy method (redirects to extract_from_media)
- `save_workflow(workflow_data: dict, output_path: str | Path) -> Path`: Save workflow to JSON
- `load_workflow(json_path: str | Path) -> dict`: Load workflow from JSON
- `get_workflow_info(workflow_data: dict) -> dict`: Get workflow metadata

### WorkflowReader

Read and extract workflows.

#### Methods

- `extract_from_media(media_path: str | Path) -> dict`: Extract from various media formats
- `extract_from_image(image_path: str | Path) -> dict`: Legacy method for images
- `load_workflow(json_path: str | Path) -> dict`: Load from JSON file
- `get_workflow_info(workflow_data: dict) -> dict`: Get workflow information

### WorkflowWriter

Save workflows to disk.

#### Methods

- `save_workflow(workflow_data: dict, output_path: str | Path, indent: int = 2) -> Path`: Save with formatting
- `save_workflow_compact(workflow_data: dict, output_path: str | Path) -> Path`: Save without formatting

## Workflow Data Format

The workflow data is stored in ComfyUI's API JSON format:

```json
{
  "prompt": {
    "1": {
      "inputs": {...},
      "class_type": "CheckpointLoaderSimple",
      "_meta": {...}
    },
    "2": {
      "inputs": {...},
      "class_type": "CLIPTextEncode",
      "_meta": {...}
    }
  },
  "extra_data": {
    "extra_pnginfo": {
      "workflow": {...}
    }
  }
}
```

## Requirements

- Python >= 3.8
- Pillow >= 9.0.0

## License

MIT License - see LICENSE file for details.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.
