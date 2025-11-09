# ComfyUI Workflow Tools - Implementation Brief

## Ground Truth: How ComfyUI Handles Workflows

This document provides detailed research and code references from the official ComfyUI repository to guide the implementation of the `comfyui-workflow-tools` package.

---

## 1. PNG Metadata Storage (Ground Truth)

### Location: `nodes.py` - `SaveImage` class (lines 1579-1610)

ComfyUI stores workflow data in PNG metadata using PIL's `PngInfo` class:

```python
def save_images(self, images, filename_prefix="ComfyUI", prompt=None, extra_pnginfo=None):
    # ... setup code ...
    
    metadata = None
    if not args.disable_metadata:
        metadata = PngInfo()
        if prompt is not None:
            metadata.add_text("prompt", json.dumps(prompt))
        if extra_pnginfo is not None:
            for x in extra_pnginfo:
                metadata.add_text(x, json.dumps(extra_pnginfo[x]))

    img.save(os.path.join(full_output_folder, file), pnginfo=metadata, compress_level=self.compress_level)
```

### Key Findings:

1. **PNG Metadata Fields:**
   - `"prompt"`: Contains the API format workflow (the execution graph)
   - `extra_pnginfo` dictionary: Can contain additional fields like `"workflow"` (UI format)

2. **Data Format:**
   - All data is JSON-encoded strings
   - Uses `json.dumps()` to serialize Python dictionaries
   - Stored as text chunks in PNG metadata

3. **How Data Flows:**
   - Hidden inputs in node definitions (line 1567):
     ```python
     "hidden": {"prompt": "PROMPT", "extra_pnginfo": "EXTRA_PNGINFO"}
     ```
   - These get passed through during execution from `execution.py` (lines 163-164):
     ```python
     if h[x] == "EXTRA_PNGINFO":
         input_data_all[x] = [extra_data.get('extra_pnginfo', None)]
     ```

---

## 2. API JSON Format (Ground Truth)

### Location: `script_examples/basic_api_example.py`

The API format is the node-based execution graph. Here's the exact structure:

```python
{
    "3": {
        "class_type": "KSampler",
        "inputs": {
            "cfg": 8,
            "denoise": 1,
            "latent_image": ["5", 0],  # [node_id, output_index]
            "model": ["4", 0],
            "negative": ["7", 0],
            "positive": ["6", 0],
            "sampler_name": "euler",
            "scheduler": "normal",
            "seed": 8566257,
            "steps": 20
        }
    },
    "4": {
        "class_type": "CheckpointLoaderSimple",
        "inputs": {
            "ckpt_name": "v1-5-pruned-emaonly.safetensors"
        }
    },
    # ... more nodes ...
}
```

### API Format Structure:

1. **Top-level keys:** Node IDs (as strings, e.g., "3", "4", "5")
2. **Each node contains:**
   - `"class_type"`: The node class name (e.g., "KSampler", "CLIPTextEncode")
   - `"inputs"`: Dictionary of input parameters
     - Simple values: numbers, strings, booleans
     - Node connections: `[node_id, output_index]` tuples
   - `"_meta"`: Optional metadata (title, position in UI, etc.)

---

## 3. Request Format to ComfyUI API

### Location: `server.py` (lines 670-710) and `basic_api_example.py`

When sending workflows to ComfyUI's `/prompt` endpoint:

```python
def queue_prompt(prompt):
    p = {"prompt": prompt}
    
    # Optional: Extra data can include metadata
    # p["extra_data"] = {
    #     "api_key_comfy_org": "comfyui-87d01e28d*******",
    #     "extra_pnginfo": {
    #         "workflow": {...}  # UI format workflow
    #     }
    # }
    
    data = json.dumps(p).encode('utf-8')
    req = request.Request("http://127.0.0.1:8188/prompt", data=data)
    request.urlopen(req)
```

### Request Structure:

```json
{
  "prompt": {
    "node_id": {
      "class_type": "NodeClass",
      "inputs": {...}
    }
  },
  "extra_data": {
    "extra_pnginfo": {
      "workflow": {...}
    },
    "client_id": "optional_client_id"
  }
}
```

---

## 4. Complete Metadata Extraction Strategy

Based on the code research, when extracting from a ComfyUI-generated PNG:

### Method 1: Extract API Format (Recommended)
```python
from PIL import Image
import json

img = Image.open("output.png")

# Extract the API format (execution graph)
if 'prompt' in img.info:
    api_workflow = json.loads(img.info['prompt'])
```

### Method 2: Extract UI Format
```python
# Extract UI format (visual workflow with positions, etc.)
if 'workflow' in img.info:
    ui_workflow = json.loads(img.info['workflow'])
```

### Method 3: Extract All Metadata
```python
# Get all metadata fields
all_metadata = {}
for key in img.info:
    try:
        all_metadata[key] = json.loads(img.info[key])
    except json.JSONDecodeError:
        all_metadata[key] = img.info[key]  # Keep as string if not JSON
```

---

## 5. Implementation Requirements for comfyui-workflow-tools

### 5.1 Reading Workflows from Images

**Must handle:**
1. ✅ PNG files with `"prompt"` metadata field (API format)
2. ✅ PNG files with `"workflow"` metadata field (UI format)
3. ✅ Files with both fields
4. ❌ Gracefully handle images without workflow data

**Code pattern to use:**
```python
from PIL import Image
import json
from pathlib import Path

def extract_from_image(image_path: Union[str, Path]) -> Dict[str, Any]:
    """Extract workflow from ComfyUI image.
    
    Priority:
    1. Try 'prompt' field (API format) - preferred for execution
    2. Fall back to 'workflow' field (UI format)
    3. Raise ValueError if neither exists
    """
    image_path = Path(image_path)
    
    if not image_path.exists():
        raise FileNotFoundError(f"Image not found: {image_path}")
    
    img = Image.open(image_path)
    
    # Prefer API format
    if 'prompt' in img.info:
        return json.loads(img.info['prompt'])
    
    # Fall back to UI format
    if 'workflow' in img.info:
        return json.loads(img.info['workflow'])
    
    raise ValueError(f"No workflow data found in {image_path}")
```

### 5.2 Saving Workflows to JSON

**Requirements:**
- Save as valid JSON with configurable indentation
- Preserve exact structure (don't modify data)
- Create parent directories if needed
- Use UTF-8 encoding

**Code pattern to use:**
```python
import json
from pathlib import Path

def save_workflow(workflow_data: Dict[str, Any], 
                 output_path: Union[str, Path],
                 indent: Optional[int] = 2) -> Path:
    """Save workflow to JSON file."""
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(workflow_data, f, indent=indent, ensure_ascii=False)
    
    return output_path
```

### 5.3 Workflow Information Extraction

**Useful metadata to extract:**
```python
def get_workflow_info(workflow_data: Dict[str, Any]) -> Dict[str, Any]:
    """Extract metadata about workflow structure."""
    
    # Handle both API format and UI format
    if 'prompt' in workflow_data:
        # This is a full request format
        nodes = workflow_data['prompt']
    else:
        # This is just the workflow/prompt
        nodes = workflow_data
    
    # Get unique node types
    node_types = list(set(
        node.get('class_type', 'Unknown')
        for node in nodes.values()
        if isinstance(node, dict)
    ))
    
    return {
        'node_count': len(nodes),
        'node_ids': list(nodes.keys()),
        'node_types': sorted(node_types),
        'has_metadata': any('_meta' in node for node in nodes.values() if isinstance(node, dict))
    }
```

---

## 6. Testing Strategy

### Test Data Sources:

1. **Generate test images:**
   - Run ComfyUI with a simple workflow
   - Save images with metadata enabled
   - Use these as ground truth test files

2. **Test cases to cover:**
   - ✅ Extract from image with `prompt` field
   - ✅ Extract from image with `workflow` field
   - ✅ Extract from image with both fields
   - ❌ Handle image without workflow data
   - ❌ Handle non-PNG files
   - ❌ Handle corrupted JSON in metadata
   - ✅ Save and reload workflow (round-trip test)

### Example Test:
```python
def test_extract_and_save_roundtrip():
    """Test extracting from image and saving to JSON."""
    # Extract from test image
    workflow = manager.extract_from_image("tests/data/test_output.png")
    
    # Verify structure
    assert 'prompt' in workflow or len(workflow) > 0
    
    # Save to JSON
    saved_path = manager.save_workflow(workflow, "tests/temp/workflow.json")
    assert saved_path.exists()
    
    # Load back
    loaded = manager.load_workflow(saved_path)
    
    # Should be identical
    assert workflow == loaded
```

---

## 7. Dependencies

### Required:
- `Pillow >= 9.0.0` - For PNG metadata reading/writing
  - Specifically uses `PIL.Image` and `PIL.PngImagePlugin.PngInfo`

### NOT Required:
- ❌ torch
- ❌ ComfyUI runtime
- ❌ Any AI/ML libraries
- ❌ numpy (unless you want to add image analysis features)

---

## 8. Code References from ComfyUI Source

### Key Files to Reference:

1. **`nodes.py`**
   - Lines 1579-1610: `SaveImage.save_images()` - How metadata is written
   - Line 1588: `metadata = PngInfo()` - Creating metadata object
   - Lines 1591-1593: Adding custom fields to `extra_pnginfo`

2. **`execution.py`**
   - Lines 163-164: How `EXTRA_PNGINFO` is passed to nodes
   - Line 128: `get_input_data()` function signature with `extra_data`

3. **`server.py`**
   - Lines 683-685: How `extra_data` is extracted from API requests
   - Line 691: How prompt queue receives the data

4. **`script_examples/basic_api_example.py`**
   - Lines 14-97: Complete example of API format structure
   - Lines 99-108: How to queue a prompt with extra_data

---

## 9. Important Notes

### Metadata Field Names (EXACT):
- ✅ `"prompt"` - API format workflow (execution graph)
- ✅ `"workflow"` - UI format workflow (visual layout + connections)
- ⚠️ Case-sensitive! Must be lowercase.

### JSON Encoding:
- All values stored as JSON strings in PNG metadata
- Must use `json.loads()` to deserialize
- Must use `json.dumps()` to serialize

### Workflow Format Differences:

**API Format (`"prompt"`):**
- Flat dictionary of node IDs to node definitions
- Used for execution
- Contains only inputs and class types
- Minimal metadata

**UI Format (`"workflow"`):**
- Contains node positions, UI state
- Contains connections as visual links
- Contains groups, reroutes, etc.
- Larger file size

**Best Practice:** 
Extract `"prompt"` field for execution/automation, `"workflow"` field for UI recreation.

---

## 10. Example Usage Patterns

### Pattern 1: Extract and Archive
```python
from comfyui_workflow import WorkflowManager
from pathlib import Path

manager = WorkflowManager()

# Archive all workflows from output directory
for img in Path("output").glob("*.png"):
    try:
        workflow = manager.extract_from_image(img)
        json_path = Path("archive") / f"{img.stem}_workflow.json"
        manager.save_workflow(workflow, json_path)
        print(f"✓ Archived: {img.name}")
    except ValueError:
        print(f"✗ Skipped: {img.name} (no workflow)")
```

### Pattern 2: Batch Process with Metadata
```python
from comfyui_workflow import WorkflowReader

reader = WorkflowReader()

# Analyze all workflows in a directory
workflows = []
for img in Path("outputs").glob("*.png"):
    try:
        wf = reader.extract_from_image(img)
        info = reader.get_workflow_info(wf)
        workflows.append({
            'file': img.name,
            'nodes': info['node_count'],
            'types': info['node_types']
        })
    except ValueError:
        pass

# Find most complex workflow
most_complex = max(workflows, key=lambda x: x['nodes'])
print(f"Most complex: {most_complex}")
```

### Pattern 3: Modify and Save
```python
from comfyui_workflow import WorkflowManager
import json

manager = WorkflowManager()

# Load workflow
workflow = manager.load_workflow("workflows/base.json")

# Modify parameters (example: change seed)
for node_id, node in workflow.items():
    if node['class_type'] == 'KSampler':
        node['inputs']['seed'] = 42

# Save modified version
manager.save_workflow(workflow, "workflows/modified.json")
```

---

## 11. Implementation Checklist

### Phase 1: Core Functionality
- [x] Create package structure
- [x] Implement `WorkflowReader.extract_from_image()`
  - [x] Handle 'prompt' field
  - [x] Handle 'workflow' field
  - [x] Error handling for missing data
- [x] Implement `WorkflowWriter.save_workflow()`
  - [x] JSON serialization
  - [x] Directory creation
  - [x] Encoding handling
- [x] Implement `WorkflowManager` facade

### Phase 2: Metadata & Analysis
- [x] Implement `get_workflow_info()`
  - [x] Node counting
  - [x] Node type extraction
  - [x] Metadata detection
- [ ] Add workflow validation (optional)
- [ ] Add workflow comparison (optional)

### Phase 3: Testing & Documentation
- [ ] Create test images with workflows
- [ ] Write unit tests
- [ ] Write integration tests
- [ ] Add usage examples
- [x] Document API format

### Phase 4: Advanced Features (Optional)
- [ ] UI to API format conversion
- [ ] Workflow visualization
- [ ] Workflow diff/merge tools
- [ ] CLI interface

---

## 12. Common Pitfalls to Avoid

### ❌ DON'T:
1. Assume all images have workflow data
2. Assume workflow data is always in 'prompt' field
3. Try to parse JSON without error handling
4. Hardcode field names with wrong case
5. Modify workflow structure during read/write
6. Use ASCII-only encoding (some workflows have unicode)

### ✅ DO:
1. Check for both 'prompt' and 'workflow' fields
2. Handle FileNotFoundError and ValueError gracefully
3. Use try/except for JSON parsing
4. Use exact field names from ComfyUI source
5. Preserve workflow structure exactly as-is
6. Use UTF-8 encoding with `ensure_ascii=False`

---

## 13. Future Considerations

### Potential Enhancements:
1. **Format Conversion:** Convert UI format to API format
2. **Workflow Validation:** Check if workflow is valid before saving
3. **Dependency Analysis:** Extract model/LoRA dependencies
4. **Version Tracking:** Track which ComfyUI version created workflow
5. **Compression:** Optional compression for large workflows
6. **Streaming:** Handle very large workflow files efficiently

### Compatibility:
- ComfyUI format may evolve
- Keep package flexible for format changes
- Consider versioning the extraction logic
- Document which ComfyUI versions are supported

---

## 14. Reference: Complete SaveImage Code

From `nodes.py` (lines 1560-1610):

```python
class SaveImage:
    def __init__(self):
        self.output_dir = folder_paths.get_output_directory()
        self.type = "output"
        self.prefix_append = ""
        self.compress_level = 4

    @classmethod
    def INPUT_TYPES(s):
        return {"required": 
                    {"images": ("IMAGE", ),
                     "filename_prefix": ("STRING", {"default": "ComfyUI"})},
                "hidden": {"prompt": "PROMPT", "extra_pnginfo": "EXTRA_PNGINFO"},
                }

    RETURN_TYPES = ()
    FUNCTION = "save_images"

    OUTPUT_NODE = True

    CATEGORY = "image"

    def save_images(self, images, filename_prefix="ComfyUI", prompt=None, extra_pnginfo=None):
        filename_prefix += self.prefix_append
        full_output_folder, filename, counter, subfolder, filename_prefix = folder_paths.get_save_image_path(filename_prefix, self.output_dir, images[0].shape[1], images[0].shape[0])
        results = list()
        for (batch_number, image) in enumerate(images):
            i = 255. * image.cpu().numpy()
            img = Image.fromarray(np.clip(i, 0, 255).astype(np.uint8))
            metadata = None
            if not args.disable_metadata:
                metadata = PngInfo()
                if prompt is not None:
                    metadata.add_text("prompt", json.dumps(prompt))
                if extra_pnginfo is not None:
                    for x in extra_pnginfo:
                        metadata.add_text(x, json.dumps(extra_pnginfo[x]))

            filename_with_batch_num = filename.replace("%batch_num%", str(batch_number))
            file = f"{filename_with_batch_num}_{counter:05}_.png"
            img.save(os.path.join(full_output_folder, file), pnginfo=metadata, compress_level=self.compress_level)
            results.append({
                "filename": file,
                "subfolder": subfolder,
                "type": self.type
            })
            counter += 1

        return { "ui": { "images": results } }
```

---

## Summary

This implementation brief provides the exact ground truth from ComfyUI's source code for how workflows are stored, structured, and extracted. Use this as the authoritative reference when implementing the `comfyui-workflow-tools` package in a separate workspace.

**Key Takeaways:**
1. Workflows are stored in PNG metadata as JSON strings
2. Two main fields: `"prompt"` (API) and `"workflow"` (UI)
3. All data is JSON-encoded with `json.dumps()`/`json.loads()`
4. No ComfyUI dependencies needed for extraction
5. Pillow is the only required library

**Start Implementation:**
1. Open new VS Code workspace with the package
2. Follow the code patterns documented here
3. Reference the exact field names and structures
4. Test with real ComfyUI-generated images
