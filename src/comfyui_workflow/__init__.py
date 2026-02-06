"""ComfyUI Workflow Tools

Tools for extracting, managing, and saving ComfyUI workflows from multiple media formats.

Supported Formats:
- Images: PNG (including APNG with 'comf' chunks), WebP (with EXIF metadata), JPEG, TIFF, GIF, BMP, SVG
- Videos: MP4, AVI, MOV, MKV, WebM
- Audio: FLAC, MP3, Opus, OGG, WAV
- Other: .latent files (safetensors format)

ComfyUI Metadata Formats Supported:
- PNG tEXt chunks: Standard 'prompt' and 'workflow' fields
- PNG 'comf' chunks: Custom chunks used in animated PNGs (APNG)
- WebP EXIF tags: Tags 0x0110 (Model) and 0x010F (Make) with 'key:json' format
- SVG: <metadata> element with CDATA containing JSON
- Video containers: Metadata tracks with 'prompt' and 'workflow' keys
- Audio containers: Container metadata (FLAC Vorbis comments, MP3 ID3 tags, etc.)
- Safetensors: __metadata__ header with 'prompt' and 'workflow' keys
"""

from .manager import WorkflowManager
from .reader import WorkflowReader
from .writer import WorkflowWriter
from .generators import ParameterExtractor, ParameterMapping, RunnerGenerator

__version__ = "0.4.0"
__all__ = [
    "WorkflowManager",
    "WorkflowReader",
    "WorkflowWriter",
    "ParameterExtractor",
    "ParameterMapping",
    "RunnerGenerator",
]

# Supported format information
SUPPORTED_IMAGE_FORMATS = ['.png', '.apng', '.webp', '.jpg', '.jpeg', '.jfif', '.tiff', '.tif', '.gif', '.bmp', '.svg']
SUPPORTED_VIDEO_FORMATS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
SUPPORTED_AUDIO_FORMATS = ['.flac', '.mp3', '.opus', '.ogg', '.wav']
SUPPORTED_OTHER_FORMATS = ['.latent', '.safetensors']

def get_supported_formats():
    """Get list of currently supported media formats."""
    return {
        'images': SUPPORTED_IMAGE_FORMATS,
        'videos': SUPPORTED_VIDEO_FORMATS,
        'audio': SUPPORTED_AUDIO_FORMATS,
        'other': SUPPORTED_OTHER_FORMATS,
    }
