"""Format-specific workflow extractors.

This module provides modular extractors for different media formats:
- ImageExtractor: PNG, WebP, JPEG, TIFF, GIF, BMP
- VectorExtractor: SVG
- VideoExtractor: MP4, WebM, AVI, MOV, MKV
- AudioExtractor: FLAC, MP3, Opus, OGG, WAV
- LatentExtractor: .latent, .safetensors files
"""

from .base import BaseExtractor
from .image import ImageExtractor
from .vector import VectorExtractor
from .video import VideoExtractor
from .audio import AudioExtractor
from .latent import LatentExtractor

__all__ = [
    'BaseExtractor',
    'ImageExtractor',
    'VectorExtractor', 
    'VideoExtractor',
    'AudioExtractor',
    'LatentExtractor',
]
