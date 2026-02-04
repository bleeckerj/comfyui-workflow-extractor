"""Video format workflow extractors.

Handles extraction from: MP4, WebM, AVI, MOV, MKV.
"""

import json
import logging
import re
import subprocess
from pathlib import Path
from typing import Any, Dict, Optional

from .base import BaseExtractor

logger = logging.getLogger(__name__)


class VideoExtractor(BaseExtractor):
    """Extract workflow data from video formats."""
    
    SUPPORTED_EXTENSIONS = ['.mp4', '.avi', '.mov', '.mkv', '.webm']
    
    @staticmethod
    def extract(file_path: Path) -> Dict[str, Any]:
        """Extract workflow from video metadata.
        
        Attempts to extract ComfyUI workflow data from video file metadata.
        Uses multiple approaches in order of reliability.
        """
        logger.info(f"Attempting video metadata extraction from {file_path}")
        
        # Try different approaches for video metadata extraction
        # PyAV first as it handles container metadata best for WebM/MKV
        approaches = [
            VideoExtractor._extract_with_pyav,
            VideoExtractor._extract_with_mutagen,
            VideoExtractor._extract_with_ffmpeg,
            VideoExtractor._extract_basic,
        ]
        
        for approach in approaches:
            try:
                result = approach(file_path)
                if result:
                    logger.info(f"Successfully extracted video metadata using {approach.__name__}")
                    return result
            except Exception as e:
                logger.debug(f"{approach.__name__} failed: {e}")
                continue
        
        raise ValueError(f"No workflow data found in video file {file_path}")

    @staticmethod
    def _extract_with_pyav(video_path: Path) -> Optional[Dict[str, Any]]:
        """Extract video metadata using PyAV library.
        
        PyAV provides excellent container metadata access for WebM, MKV, MP4, etc.
        """
        try:
            import av
            
            container = av.open(str(video_path))
            metadata = container.metadata
            
            # Check for ComfyUI metadata fields - prioritize 'prompt' over 'workflow'
            for field in ['prompt', 'workflow']:
                if field in metadata:
                    try:
                        container.close()
                        return json.loads(metadata[field])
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
            logger.debug("PyAV not available for video extraction")
            return None
        except Exception as e:
            logger.debug(f"PyAV video extraction failed: {e}")
            return None

    @staticmethod
    def _extract_with_mutagen(video_path: Path) -> Optional[Dict[str, Any]]:
        """Try extracting video metadata using mutagen library."""
        try:
            from mutagen import File as MutagenFile
            
            media_file = MutagenFile(str(video_path))
            if media_file is None:
                return None
            
            # Check various metadata fields
            metadata_fields = ['COMM::eng', 'TXXX:COMFYUI_WORKFLOW', 'TXXX:workflow', 'TXXX:prompt']
            
            for field in metadata_fields:
                if field in media_file:
                    value = str(media_file[field][0])
                    try:
                        return json.loads(value)
                    except json.JSONDecodeError:
                        continue
            
            # Check for generic comment fields
            for key, value in media_file.items():
                if isinstance(value, list) and len(value) > 0:
                    try:
                        return json.loads(str(value[0]))
                    except (json.JSONDecodeError, TypeError):
                        continue
            
            return None
            
        except ImportError:
            logger.debug("mutagen not available")
            return None
        except Exception as e:
            logger.debug(f"mutagen extraction failed: {e}")
            return None
    
    @staticmethod 
    def _extract_with_ffmpeg(video_path: Path) -> Optional[Dict[str, Any]]:
        """Try extracting video metadata using ffmpeg subprocess."""
        try:
            # Use ffprobe to extract metadata
            cmd = [
                'ffprobe', '-v', 'quiet', '-print_format', 'json', 
                '-show_format', '-show_streams', str(video_path)
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
            
            if result.returncode != 0:
                return None
            
            metadata = json.loads(result.stdout)
            
            # Check format tags
            format_tags = metadata.get('format', {}).get('tags', {})
            for key, value in format_tags.items():
                if any(keyword in key.lower() for keyword in ['workflow', 'prompt', 'comfyui']):
                    try:
                        return json.loads(value)
                    except json.JSONDecodeError:
                        continue
            
            # Check stream tags
            for stream in metadata.get('streams', []):
                stream_tags = stream.get('tags', {})
                for key, value in stream_tags.items():
                    if any(keyword in key.lower() for keyword in ['workflow', 'prompt', 'comfyui']):
                        try:
                            return json.loads(value)
                        except json.JSONDecodeError:
                            continue
            
            return None
            
        except (subprocess.TimeoutExpired, subprocess.CalledProcessError, FileNotFoundError):
            logger.debug("ffprobe not available or failed")
            return None
        except Exception as e:
            logger.debug(f"ffprobe extraction failed: {e}")
            return None
    
    @staticmethod
    def _extract_basic(video_path: Path) -> Optional[Dict[str, Any]]:
        """Basic video metadata extraction using Python built-ins.
        
        Scans file headers and footers for JSON patterns.
        """
        try:
            with open(video_path, 'rb') as f:
                # Read first 64KB and last 64KB to look for metadata
                content_start = f.read(65536).decode('utf-8', errors='ignore')
                f.seek(-65536, 2)  # Seek to 64KB from end
                content_end = f.read(65536).decode('utf-8', errors='ignore')
                
                content = content_start + content_end
                
                # Look for JSON patterns that might be ComfyUI workflows
                json_patterns = [
                    r'\{"prompt":\s*\{[^}]+\}[^}]*\}',
                    r'\{"workflow":\s*\{[^}]+\}[^}]*\}',
                    r'\{[^}]*"class_type":[^}]*\}',
                ]
                
                for pattern in json_patterns:
                    matches = re.findall(pattern, content, re.DOTALL)
                    for match in matches:
                        try:
                            potential_workflow = json.loads(match)
                            if BaseExtractor.validate_workflow_structure(potential_workflow):
                                return potential_workflow
                        except json.JSONDecodeError:
                            continue
                
                return None
                
        except Exception as e:
            logger.debug(f"Basic video extraction failed: {e}")
            return None
