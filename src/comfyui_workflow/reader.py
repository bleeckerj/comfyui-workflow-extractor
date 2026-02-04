"""Workflow reading and extraction utilities.

This module provides the main WorkflowReader class that dispatches
to format-specific extractors for workflow data extraction.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Union

from .extractors import (
    ImageExtractor,
    VectorExtractor,
    VideoExtractor,
    AudioExtractor,
    LatentExtractor,
)
from .extractors.base import BaseExtractor
from .extractors.image import EXIF_TAG_MODEL, EXIF_TAG_MAKE

# Set up logging
logger = logging.getLogger(__name__)

# Re-export constants for backward compatibility
VIDEO_FORMATS = VideoExtractor.SUPPORTED_EXTENSIONS
AUDIO_FORMATS = AudioExtractor.SUPPORTED_EXTENSIONS
LATENT_FORMATS = LatentExtractor.SUPPORTED_EXTENSIONS


class WorkflowReader:
    """Extract and read ComfyUI workflows.
    
    Handles reading workflows from various media formats and JSON files,
    and extracting information about workflow structure.
    
    Supported formats:
    - Images: PNG, APNG, WebP, JPEG, TIFF, GIF, BMP
    - Vector: SVG
    - Video: MP4, WebM, AVI, MOV, MKV
    - Audio: FLAC, MP3, Opus, OGG, WAV
    - Latent: .latent, .safetensors
    """
    
    @staticmethod
    def extract_from_media(media_path: Union[str, Path]) -> Dict[str, Any]:
        """Extract workflow API JSON from media file metadata.
        
        ComfyUI embeds workflow data in metadata fields across various formats.
        This method automatically detects the format and uses the appropriate
        extractor.
        
        Args:
            media_path: Path to the media file (image, video, audio, or latent)
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            ValueError: If no workflow data found in media file
            FileNotFoundError: If media file doesn't exist
            OSError: If file format is not supported or corrupted
        """
        media_path = Path(media_path)
        
        if not media_path.exists():
            raise FileNotFoundError(f"Media file not found: {media_path}")
        
        ext = media_path.suffix.lower()
        
        try:
            # Route to appropriate extractor based on file extension
            if ext in ImageExtractor.SUPPORTED_EXTENSIONS:
                return ImageExtractor.extract(media_path)
            elif ext in VectorExtractor.SUPPORTED_EXTENSIONS:
                return VectorExtractor.extract(media_path)
            elif ext in VideoExtractor.SUPPORTED_EXTENSIONS:
                return VideoExtractor.extract(media_path)
            elif ext in AudioExtractor.SUPPORTED_EXTENSIONS:
                return AudioExtractor.extract(media_path)
            elif ext in LatentExtractor.SUPPORTED_EXTENSIONS:
                return LatentExtractor.extract(media_path)
            else:
                # Fallback: try generic image extraction
                return ImageExtractor._extract_from_generic(media_path)
                
        except Exception as e:
            logger.error(f"Failed to extract workflow from {media_path}: {e}")
            raise ValueError(f"No workflow data found in {media_path}") from e
    
    @staticmethod
    def extract_from_image(image_path: Union[str, Path]) -> Dict[str, Any]:
        """Extract workflow API JSON from image metadata.
        
        Legacy method for backward compatibility. 
        Now redirects to extract_from_media for broader format support.
        
        Args:
            image_path: Path to the image file
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            ValueError: If no workflow data found in image
            FileNotFoundError: If image file doesn't exist
        """
        return WorkflowReader.extract_from_media(image_path)
    
    # Backward compatibility: expose internal methods for tests
    @staticmethod
    def _extract_comf_chunks(image_path: Path) -> Dict[str, Any]:
        """Extract data from ComfyUI's custom 'comf' PNG chunks.
        
        Exposed for backward compatibility with existing tests.
        """
        return ImageExtractor._extract_comf_chunks(image_path)
    
    @staticmethod
    def _parse_comfyui_exif_value(value: str):
        """Parse ComfyUI's EXIF value format 'key:{json}'.
        
        Exposed for backward compatibility with existing tests.
        """
        return ImageExtractor._parse_comfyui_exif_value(value)
    
    @staticmethod
    def _validate_workflow_structure(data: Any) -> bool:
        """Validate that data looks like a ComfyUI workflow.
        
        Exposed for backward compatibility.
        """
        return BaseExtractor.validate_workflow_structure(data)
    
    @staticmethod
    def load_workflow(json_path: Union[str, Path]) -> Dict[str, Any]:
        """Load workflow from JSON file.
        
        Args:
            json_path: Path to the JSON workflow file
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            FileNotFoundError: If JSON file doesn't exist
            json.JSONDecodeError: If file contains invalid JSON
        """
        json_path = Path(json_path)
        
        if not json_path.exists():
            raise FileNotFoundError(f"JSON file not found: {json_path}")
        
        with open(json_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    @staticmethod
    def get_workflow_info(workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract metadata about the workflow.
        
        Args:
            workflow_data: The workflow dictionary
            
        Returns:
            Dictionary with metadata including:
                - node_count: Number of nodes in workflow
                - nodes: List of node IDs
                - has_metadata: Whether extra metadata is present
                - node_types: List of unique node class types
        """
        prompt = workflow_data.get('prompt', {})
        
        # Get unique node types
        node_types = list(set(
            node.get('class_type', 'Unknown') 
            for node in prompt.values()
        ))
        
        info = {
            'node_count': len(prompt),
            'nodes': list(prompt.keys()),
            'has_metadata': 'extra_data' in workflow_data,
            'node_types': sorted(node_types)
        }
        
        return info
