"""Audio format workflow extractors.

Handles extraction from: FLAC, MP3, Opus, OGG, WAV.
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, Optional

from .base import BaseExtractor

logger = logging.getLogger(__name__)


class AudioExtractor(BaseExtractor):
    """Extract workflow data from audio formats."""
    
    SUPPORTED_EXTENSIONS = ['.flac', '.mp3', '.opus', '.ogg', '.wav']
    
    @staticmethod
    def extract(file_path: Path) -> Dict[str, Any]:
        """Extract workflow from audio file metadata.
        
        ComfyUI stores metadata in audio files (FLAC, MP3, Opus) using
        container-level metadata with 'prompt' and 'workflow' keys.
        
        Uses PyAV or mutagen for extraction.
        """
        # Try PyAV first (same library ComfyUI uses to write)
        result = AudioExtractor._extract_with_pyav(file_path)
        if result:
            return result
        
        # Fall back to mutagen
        result = AudioExtractor._extract_with_mutagen(file_path)
        if result:
            return result
        
        raise ValueError(f"No workflow data found in audio file {file_path}")

    @staticmethod
    def _extract_with_pyav(audio_path: Path) -> Optional[Dict[str, Any]]:
        """Extract audio metadata using PyAV library."""
        try:
            import av
            
            container = av.open(str(audio_path))
            metadata = container.metadata
            
            # Check for ComfyUI metadata fields
            for field in ['prompt', 'workflow']:
                if field in metadata:
                    try:
                        result = json.loads(metadata[field])
                        container.close()
                        return result
                    except json.JSONDecodeError:
                        continue
            
            # Check all metadata for JSON content
            for key, value in metadata.items():
                if isinstance(value, str) and value.startswith('{'):
                    try:
                        data = json.loads(value)
                        if BaseExtractor.validate_workflow_structure(data):
                            container.close()
                            return data
                    except json.JSONDecodeError:
                        continue
            
            container.close()
            return None
            
        except ImportError:
            logger.debug("PyAV not available for audio extraction")
            return None
        except Exception as e:
            logger.debug(f"PyAV audio extraction failed: {e}")
            return None

    @staticmethod
    def _extract_with_mutagen(audio_path: Path) -> Optional[Dict[str, Any]]:
        """Extract audio metadata using mutagen library."""
        try:
            from mutagen import File as MutagenFile
            
            audio = MutagenFile(str(audio_path))
            if audio is None:
                return None
            
            # For FLAC files - check Vorbis comments
            if hasattr(audio, 'tags') and audio.tags:
                for field in ['prompt', 'workflow', 'PROMPT', 'WORKFLOW']:
                    if field in audio.tags:
                        try:
                            value = audio.tags[field]
                            if isinstance(value, list):
                                value = value[0]
                            return json.loads(str(value))
                        except (json.JSONDecodeError, IndexError):
                            continue
            
            # For MP3 files - check ID3 tags (TXXX frames)
            if hasattr(audio, 'tags') and audio.tags:
                for key in audio.tags.keys():
                    if 'TXXX' in str(key) or key.lower() in ['prompt', 'workflow']:
                        try:
                            value = audio.tags[key]
                            if hasattr(value, 'text'):
                                value = value.text[0] if value.text else str(value)
                            elif isinstance(value, list):
                                value = value[0]
                            return json.loads(str(value))
                        except (json.JSONDecodeError, IndexError, AttributeError):
                            continue
            
            return None
            
        except ImportError:
            logger.debug("mutagen not available for audio extraction")
            return None
        except Exception as e:
            logger.debug(f"mutagen audio extraction failed: {e}")
            return None
