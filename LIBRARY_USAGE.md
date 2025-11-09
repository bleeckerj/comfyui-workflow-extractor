# Using ComfyUI Workflow Tools as a Python Library

## Installation Options

### Option 1: Install from Source (Recommended for Development)
```bash
# Clone or download the repository
git clone <your-repo-url>
cd comfyui-workflow-tools

# Install in development mode (editable install)
pip install -e .
```

### Option 2: Install from Git Repository
```bash
# Install directly from Git
pip install git+https://github.com/yourusername/comfyui-workflow-tools.git

# Or install specific branch/tag
pip install git+https://github.com/yourusername/comfyui-workflow-tools.git@main
```

### Option 3: Add to Requirements File
```txt
# requirements.txt
git+https://github.com/yourusername/comfyui-workflow-tools.git

# Or with specific commit/tag
git+https://github.com/yourusername/comfyui-workflow-tools.git@v0.2.0
```

### Future: PyPI Installation (When Published)
```bash
# Once published to PyPI, installation will be simpler:
pip install comfyui-workflow-tools>=0.2.0
```

## Usage in Other Projects

### Basic Import and Usage
```python
from comfyui_workflow import WorkflowManager

# Initialize the manager
manager = WorkflowManager()

# Extract workflow from any supported media file
workflow_data = manager.extract_from_media("path/to/comfyui_image.png")
workflow_data = manager.extract_from_media("path/to/comfyui_video.mp4")

# The workflow_data is a Python dictionary with the complete ComfyUI workflow
# Format: {node_id: {inputs: {...}, class_type: "...", ...}, ...}
print(f"Workflow has {len(workflow_data)} nodes")
```

### Advanced Usage with Error Handling
```python
from comfyui_workflow import WorkflowManager, WorkflowReader, WorkflowWriter
from pathlib import Path
import json

def extract_and_save_workflow(input_file, output_file=None):
    """
    Extract ComfyUI workflow from media file and optionally save to JSON.
    
    Args:
        input_file (str): Path to ComfyUI-generated media file
        output_file (str, optional): Output JSON file path
    
    Returns:
        dict: Extracted workflow data or None if failed
    """
    try:
        manager = WorkflowManager()
        workflow_data = manager.extract_from_media(input_file)
        
        if workflow_data:
            print(f"✅ Successfully extracted workflow with {len(workflow_data)} nodes")
            
            if output_file:
                # Save to JSON file
                with open(output_file, 'w', encoding='utf-8') as f:
                    json.dump(workflow_data, f, indent=2, ensure_ascii=False)
                print(f"💾 Saved workflow to {output_file}")
            
            return workflow_data
        else:
            print("❌ No workflow data found in file")
            return None
            
    except Exception as e:
        print(f"❌ Error extracting workflow: {e}")
        return None

# Usage example
workflow = extract_and_save_workflow(
    "my_comfyui_image.png", 
    "extracted_workflow.json"
)
```

### Batch Processing Multiple Files
```python
from comfyui_workflow import WorkflowManager
from pathlib import Path
import json

def batch_extract_workflows(input_directory, output_directory=None):
    """
    Extract workflows from all ComfyUI media files in a directory.
    
    Args:
        input_directory (str): Directory containing ComfyUI media files  
        output_directory (str, optional): Directory to save extracted JSONs
    
    Returns:
        dict: Results summary
    """
    manager = WorkflowManager()
    input_path = Path(input_directory)
    
    # Supported file extensions
    supported_extensions = {'.png', '.webp', '.jpg', '.jpeg', '.tiff', '.gif', '.bmp',
                          '.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv'}
    
    results = {
        'success': [],
        'failed': [],
        'no_workflow': []
    }
    
    for file_path in input_path.iterdir():
        if file_path.suffix.lower() in supported_extensions:
            try:
                workflow_data = manager.extract_from_media(str(file_path))
                
                if workflow_data:
                    results['success'].append(str(file_path))
                    
                    # Save extracted workflow if output directory specified
                    if output_directory:
                        output_path = Path(output_directory)
                        output_path.mkdir(exist_ok=True)
                        
                        output_file = output_path / f"{file_path.stem}_workflow.json"
                        with open(output_file, 'w', encoding='utf-8') as f:
                            json.dump(workflow_data, f, indent=2, ensure_ascii=False)
                            
                else:
                    results['no_workflow'].append(str(file_path))
                    
            except Exception as e:
                results['failed'].append((str(file_path), str(e)))
                
    return results

# Usage example
results = batch_extract_workflows("./comfyui_outputs", "./extracted_workflows")
print(f"✅ Success: {len(results['success'])}")
print(f"❌ Failed: {len(results['failed'])}")
print(f"⚠️  No workflow: {len(results['no_workflow'])}")
```

### Integration with Web Frameworks (Flask Example)
```python
from flask import Flask, request, jsonify, send_file
from comfyui_workflow import WorkflowManager
import tempfile
import json
from pathlib import Path

app = Flask(__name__)
manager = WorkflowManager()

@app.route('/extract-workflow', methods=['POST'])
def extract_workflow_endpoint():
    """API endpoint to extract ComfyUI workflow from uploaded media file."""
    
    if 'file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    try:
        # Save uploaded file temporarily
        with tempfile.NamedTemporaryFile(delete=False, suffix=Path(file.filename).suffix) as tmp_file:
            file.save(tmp_file.name)
            
            # Extract workflow
            workflow_data = manager.extract_from_media(tmp_file.name)
            
            # Clean up temporary file
            Path(tmp_file.name).unlink()
            
            if workflow_data:
                return jsonify({
                    'success': True,
                    'workflow': workflow_data,
                    'node_count': len(workflow_data),
                    'filename': file.filename
                })
            else:
                return jsonify({
                    'success': False,
                    'error': 'No ComfyUI workflow found in file'
                }), 400
                
    except Exception as e:
        return jsonify({
            'success': False,
            'error': f'Processing error: {str(e)}'
        }), 500

if __name__ == '__main__':
    app.run(debug=True)
```

### Using Individual Components
```python
# Import specific components for fine-grained control
from comfyui_workflow.reader import WorkflowReader
from comfyui_workflow.writer import WorkflowWriter

# Direct reader usage
reader = WorkflowReader()
workflow_data = reader.extract_from_media("image.png")

# Direct writer usage  
writer = WorkflowWriter()
writer.save_workflow(workflow_data, "output.json")
```

## Supported File Formats

### Images
- **PNG** - Primary ComfyUI format with embedded metadata
- **WebP** - With XMP metadata support
- **JPEG** - EXIF and XMP metadata
- **TIFF** - Comprehensive metadata support
- **GIF** - Comment-based metadata
- **BMP** - Custom metadata fields

### Videos  
- **MP4** - User comment metadata
- **AVI** - Custom metadata fields
- **MOV** - QuickTime user data
- **MKV** - Matroska tags
- **FLV** - Flash video metadata
- **WMV** - Windows Media metadata

## Error Handling

The library provides graceful error handling:

```python
from comfyui_workflow import WorkflowManager

manager = WorkflowManager()

# The extract_from_media method returns None if:
# - File doesn't exist
# - File format not supported  
# - No ComfyUI workflow metadata found
# - File is corrupted or unreadable

result = manager.extract_from_media("some_file.png")

if result is None:
    print("No workflow found or error occurred")
else:
    print(f"Found workflow with {len(result)} nodes")
```

## Performance Considerations

- **Memory Usage**: Large video files may require significant memory for metadata parsing
- **File I/O**: The library reads metadata sections only, not entire media files
- **Caching**: Consider caching extracted workflows for frequently accessed files
- **Batch Processing**: Use multiprocessing for large batch operations

## Dependencies

### Core Dependencies (always installed)
- `Pillow >= 9.0.0` - Image metadata extraction
- `mutagen >= 1.45.0` - Video metadata extraction
- `pathlib` - File path handling (Python 3.4+)

## License

This library is provided under the same license as the main project. See LICENSE file for details.