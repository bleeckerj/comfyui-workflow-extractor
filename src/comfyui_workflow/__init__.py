"""ComfyUI Workflow Tools

Tools for extracting, managing, and saving ComfyUI workflows from multiple media formats.

Supported Formats:
- Images: PNG, WebP, JPEG, TIFF, GIF, BMP
- Videos: MP4, AVI, MOV (future support)
"""

from .manager import WorkflowManager
from .reader import WorkflowReader
from .writer import WorkflowWriter

__version__ = "0.2.0"
__all__ = ["WorkflowManager", "WorkflowReader", "WorkflowWriter"]

# Supported format information
SUPPORTED_IMAGE_FORMATS = ['.png', '.apng', '.webp', '.jpg', '.jpeg', '.jfif', '.tiff', '.tif', '.gif', '.bmp']
FUTURE_VIDEO_FORMATS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']

def get_supported_formats():
    """Get list of currently supported media formats."""
    return {
        'images': SUPPORTED_IMAGE_FORMATS,
        'videos_future': FUTURE_VIDEO_FORMATS
    }
