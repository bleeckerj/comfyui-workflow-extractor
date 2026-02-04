"""Latent file format workflow extractors.

Handles extraction from: .latent, .safetensors files.
"""

import json
import logging
import struct
from pathlib import Path
from typing import Any, Dict, Optional

from .base import BaseExtractor

logger = logging.getLogger(__name__)


class LatentExtractor(BaseExtractor):
    """Extract workflow data from latent/safetensors files."""
    
    SUPPORTED_EXTENSIONS = ['.latent', '.safetensors']
    
    @staticmethod
    def extract(file_path: Path) -> Dict[str, Any]:
        """Extract workflow from .latent or .safetensors file metadata.
        
        ComfyUI stores workflow metadata in safetensors format files,
        which includes .latent files. The metadata is stored in the
        safetensors header with 'prompt' and 'workflow' keys.
        """
        try:
            # Try safetensors library first
            result = LatentExtractor._extract_with_safetensors(file_path)
            if result:
                return result
            
            # Fall back to manual header parsing
            result = LatentExtractor._extract_manual(file_path)
            if result:
                return result
            
            raise ValueError(f"No workflow data found in latent file {file_path}")
            
        except Exception as e:
            raise ValueError(f"Failed to extract workflow from latent file: {e}") from e

    @staticmethod
    def _extract_with_safetensors(latent_path: Path) -> Optional[Dict[str, Any]]:
        """Extract latent file metadata using safetensors library."""
        try:
            # We don't actually need the library, just parse the header manually
            # This method exists for future safetensors library integration
            return LatentExtractor._extract_manual(latent_path)
            
        except ImportError:
            logger.debug("safetensors library not available")
            return None
        except Exception as e:
            logger.debug(f"safetensors extraction failed: {e}")
            return None

    @staticmethod
    def _extract_manual(latent_path: Path) -> Optional[Dict[str, Any]]:
        """Manually parse safetensors header for metadata.
        
        Safetensors format:
        - 8 bytes: header size (little-endian uint64)
        - N bytes: JSON header
        - Remaining: tensor data
        
        The header contains __metadata__ with prompt/workflow data.
        """
        try:
            with open(latent_path, 'rb') as f:
                # Read header size (8 bytes, little-endian uint64)
                header_size_bytes = f.read(8)
                if len(header_size_bytes) < 8:
                    return None
                
                header_size = struct.unpack('<Q', header_size_bytes)[0]
                
                # Sanity check - header shouldn't be too large
                if header_size > 10 * 1024 * 1024:  # 10MB max
                    logger.debug(f"Header size too large: {header_size}")
                    return None
                
                # Read and parse header
                header_bytes = f.read(header_size)
                header = json.loads(header_bytes.decode('utf-8'))
            
            # Metadata is in __metadata__ key
            metadata = header.get('__metadata__', {})
            
            # Check for ComfyUI fields - prioritize 'prompt' over 'workflow'
            for field in ['prompt', 'workflow']:
                if field in metadata:
                    value = metadata[field]
                    if isinstance(value, str):
                        try:
                            return json.loads(value)
                        except json.JSONDecodeError:
                            continue
                    elif isinstance(value, dict):
                        return value
            
            # Check all metadata for JSON content
            for key, value in metadata.items():
                if isinstance(value, str) and value.startswith('{'):
                    try:
                        data = json.loads(value)
                        if BaseExtractor.validate_workflow_structure(data):
                            return data
                    except json.JSONDecodeError:
                        continue
            
            return None
            
        except Exception as e:
            logger.debug(f"Manual latent extraction failed: {e}")
            return None
