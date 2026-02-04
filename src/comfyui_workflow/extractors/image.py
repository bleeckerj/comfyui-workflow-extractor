"""Image format workflow extractors.

Handles extraction from: PNG, APNG, WebP, JPEG, TIFF, GIF, BMP.
"""

import json
import logging
import struct
from pathlib import Path
from typing import Any, Dict, Optional

from PIL import Image

from .base import BaseExtractor

logger = logging.getLogger(__name__)

# ComfyUI EXIF tag constants for WebP metadata
EXIF_TAG_MODEL = 0x0110  # Used for 'prompt' data
EXIF_TAG_MAKE = 0x010F   # Used for 'workflow' data


class ImageExtractor(BaseExtractor):
    """Extract workflow data from raster image formats."""
    
    # Supported extensions mapped to extraction methods
    SUPPORTED_EXTENSIONS = {
        '.png': '_extract_from_png',
        '.apng': '_extract_from_png',
        '.webp': '_extract_from_webp',
        '.jpg': '_extract_from_jpeg',
        '.jpeg': '_extract_from_jpeg',
        '.jfif': '_extract_from_jpeg',
        '.tiff': '_extract_from_tiff',
        '.tif': '_extract_from_tiff',
        '.gif': '_extract_from_gif',
        '.bmp': '_extract_from_bmp',
    }
    
    @staticmethod
    def extract(file_path: Path) -> Dict[str, Any]:
        """Extract workflow from image metadata.
        
        Routes to format-specific extraction based on file extension.
        """
        ext = file_path.suffix.lower()
        
        method_name = ImageExtractor.SUPPORTED_EXTENSIONS.get(ext)
        if not method_name:
            return ImageExtractor._extract_from_generic(file_path)
        
        method = getattr(ImageExtractor, method_name)
        return method(file_path)
    
    @staticmethod
    def _extract_from_png(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from PNG metadata fields.
        
        Supports both standard tEXt chunks and ComfyUI's custom 'comf' chunks
        used for animated PNGs (APNG).
        """
        img = Image.open(image_path)
        
        # Try 'prompt' first (API format) from standard tEXt chunks
        if 'prompt' in img.info:
            return json.loads(img.info['prompt'])
        
        # Try 'workflow' (UI format) from standard tEXt chunks
        if 'workflow' in img.info:
            return json.loads(img.info['workflow'])
        
        # Try other potential ComfyUI fields from tEXt chunks
        for field in ['comfyui_workflow', 'comfy_workflow', 'parameters']:
            if field in img.info:
                try:
                    return json.loads(img.info[field])
                except (json.JSONDecodeError, TypeError):
                    continue
        
        # Try to extract from ComfyUI's custom 'comf' chunks (used in APNG)
        comf_data = ImageExtractor._extract_comf_chunks(image_path)
        if comf_data:
            result = BaseExtractor.extract_priority_field(comf_data)
            if result:
                return result
        
        raise ValueError("No workflow data found in PNG metadata")

    @staticmethod
    def _extract_comf_chunks(image_path: Path) -> Dict[str, Any]:
        """Extract data from ComfyUI's custom 'comf' PNG chunks.
        
        ComfyUI stores metadata in APNG files using custom 'comf' chunks
        with the format: key\\x00json_data (null-separated key and value).
        
        Returns:
            Dictionary mapping chunk keys to parsed JSON data
        """
        result = {}
        
        try:
            with open(image_path, 'rb') as f:
                # Verify PNG signature
                signature = f.read(8)
                if signature != b'\x89PNG\r\n\x1a\n':
                    return result
                
                # Read chunks
                while True:
                    # Read chunk length (4 bytes, big-endian)
                    length_bytes = f.read(4)
                    if len(length_bytes) < 4:
                        break
                    
                    length = struct.unpack('>I', length_bytes)[0]
                    
                    # Read chunk type (4 bytes)
                    chunk_type = f.read(4)
                    if len(chunk_type) < 4:
                        break
                    
                    # Read chunk data
                    chunk_data = f.read(length)
                    
                    # Read CRC (4 bytes) - skip verification
                    f.read(4)
                    
                    # Check for 'comf' chunk (ComfyUI custom chunk)
                    if chunk_type == b'comf':
                        try:
                            # Data format: key\x00json_data
                            if b'\x00' in chunk_data:
                                null_pos = chunk_data.index(b'\x00')
                                key = chunk_data[:null_pos].decode('latin-1')
                                json_str = chunk_data[null_pos + 1:].decode('latin-1')
                                result[key] = json.loads(json_str)
                                logger.debug(f"Found 'comf' chunk with key: {key}")
                        except (json.JSONDecodeError, UnicodeDecodeError) as e:
                            logger.debug(f"Failed to parse 'comf' chunk: {e}")
                            continue
                    
                    # Stop at IEND chunk
                    if chunk_type == b'IEND':
                        break
                        
        except Exception as e:
            logger.debug(f"Error reading PNG chunks: {e}")
        
        return result

    @staticmethod
    def _extract_from_webp(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from WebP metadata.
        
        Supports ComfyUI's EXIF-based metadata format where data is stored
        in specific EXIF tags with 'key:json' format.
        """
        img = Image.open(image_path)
        
        # Check for XMP/standard fields first
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'comfyui_workflow', 'parameters']:
                if field in img.info:
                    try:
                        return json.loads(img.info[field])
                    except (json.JSONDecodeError, TypeError):
                        continue
            
            # Check XMP data if available
            if 'xmp' in img.info:
                result = ImageExtractor._parse_xmp_metadata(img.info['xmp'])
                if result:
                    return result
        
        # Try ComfyUI's EXIF-based metadata format
        exif_data = ImageExtractor._extract_webp_exif_metadata(img)
        if exif_data:
            result = BaseExtractor.extract_priority_field(exif_data)
            if result:
                return result
        
        raise ValueError("No workflow data found in WebP metadata")

    @staticmethod
    def _parse_xmp_metadata(xmp_data: Any) -> Optional[Dict[str, Any]]:
        """Parse XMP metadata for workflow data."""
        if isinstance(xmp_data, bytes):
            xmp_str = xmp_data.decode('utf-8', errors='ignore')
        else:
            xmp_str = str(xmp_data)
        
        # Look for ComfyUI workflow data in XMP
        for marker in ['prompt', 'workflow', 'comfyui']:
            if marker in xmp_str.lower():
                try:
                    start = xmp_str.find('{')
                    end = xmp_str.rfind('}') + 1
                    if start >= 0 and end > start:
                        potential_json = xmp_str[start:end]
                        return json.loads(potential_json)
                except (json.JSONDecodeError, ValueError):
                    continue
        
        return None

    @staticmethod
    def _extract_webp_exif_metadata(img: Image.Image) -> Dict[str, Any]:
        """Extract ComfyUI metadata from WebP EXIF tags.
        
        ComfyUI stores metadata in EXIF tags with format 'key:{json}':
        - Tag 0x0110 (Model): Contains 'prompt:{json}'
        - Tag 0x010F (Make) and decrementing: Contains 'workflow:{json}', etc.
        """
        result = {}
        
        try:
            exif = img.getexif()
            if not exif:
                return result
            
            # Check ComfyUI's known EXIF tags
            comfyui_tags = [EXIF_TAG_MODEL, EXIF_TAG_MAKE]
            comfyui_tags.extend(range(EXIF_TAG_MAKE - 1, EXIF_TAG_MAKE - 10, -1))
            
            for tag_id in comfyui_tags:
                if tag_id in exif:
                    value = exif[tag_id]
                    if isinstance(value, str):
                        parsed = ImageExtractor._parse_comfyui_exif_value(value)
                        if parsed:
                            key, data = parsed
                            result[key] = data
                            logger.debug(f"Found ComfyUI EXIF data in tag {hex(tag_id)}: {key}")
                            
        except Exception as e:
            logger.debug(f"Error reading WebP EXIF metadata: {e}")
        
        return result

    @staticmethod
    def _parse_comfyui_exif_value(value: str) -> Optional[tuple]:
        """Parse ComfyUI's EXIF value format 'key:{json}'.
        
        Args:
            value: String in format 'key:{json_data}'
            
        Returns:
            Tuple of (key, parsed_json) or None if parsing fails
        """
        try:
            colon_pos = value.find(':')
            if colon_pos == -1:
                return None
            
            key = value[:colon_pos]
            json_str = value[colon_pos + 1:]
            
            # Validate key is a reasonable identifier
            if not key or not key.replace('_', '').isalnum():
                return None
            
            data = json.loads(json_str)
            return (key, data)
            
        except (json.JSONDecodeError, ValueError) as e:
            logger.debug(f"Failed to parse ComfyUI EXIF value: {e}")
            return None
    
    @staticmethod  
    def _extract_from_jpeg(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from JPEG EXIF/metadata."""
        img = Image.open(image_path)
        
        # Check standard info fields first
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'parameters', 'comment']:
                if field in img.info:
                    result = BaseExtractor.try_parse_json(img.info[field])
                    if result:
                        return result
        
        # Check EXIF data
        if hasattr(img, '_getexif') and img._getexif():
            exif_data = img._getexif()
            for tag_id, value in exif_data.items():
                result = BaseExtractor.try_parse_json(value)
                if result:
                    return result
        
        # Check for UserComment in EXIF (tag 37510)
        try:
            from PIL.ExifTags import TAGS
            exif = img.getexif()
            for tag_id, value in exif.items():
                tag_name = TAGS.get(tag_id, tag_id)
                if tag_name in ['UserComment', 'ImageDescription', 'Software']:
                    result = BaseExtractor.try_parse_json(value)
                    if result:
                        return result
        except Exception:
            pass
        
        raise ValueError("No workflow data found in JPEG metadata")
    
    @staticmethod
    def _extract_from_tiff(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from TIFF tags."""
        img = Image.open(image_path)
        
        # Check standard info fields
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'parameters']:
                if field in img.info:
                    result = BaseExtractor.try_parse_json(img.info[field])
                    if result:
                        return result
        
        # Check TIFF tags
        if hasattr(img, 'tag_v2'):
            tag_dict = img.tag_v2
            for tag_id, value in tag_dict.items():
                result = BaseExtractor.try_parse_json(value)
                if result:
                    return result
        
        raise ValueError("No workflow data found in TIFF metadata")
    
    @staticmethod
    def _extract_from_gif(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from GIF metadata."""
        img = Image.open(image_path)
        
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'comment', 'parameters']:
                if field in img.info:
                    result = BaseExtractor.try_parse_json(img.info[field])
                    if result:
                        return result
        
        raise ValueError("No workflow data found in GIF metadata")
    
    @staticmethod
    def _extract_from_bmp(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from BMP metadata."""
        img = Image.open(image_path)
        
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'parameters']:
                if field in img.info:
                    result = BaseExtractor.try_parse_json(img.info[field])
                    if result:
                        return result
        
        raise ValueError("No workflow data found in BMP metadata")

    @staticmethod
    def _extract_from_generic(media_path: Path) -> Dict[str, Any]:
        """Generic metadata extraction fallback for unknown formats."""
        try:
            img = Image.open(media_path)
            
            if hasattr(img, 'info'):
                for field in ['prompt', 'workflow', 'parameters', 'comment', 'description']:
                    if field in img.info:
                        result = BaseExtractor.try_parse_json(img.info[field])
                        if result:
                            return result
            
            raise ValueError("No workflow data found in generic metadata extraction")
            
        except Exception as e:
            raise ValueError(f"Cannot extract metadata from {media_path.suffix} format") from e
