"""Workflow reading and extraction utilities."""

from PIL import Image
import json
import re
from pathlib import Path
from typing import Dict, Any, List, Union, Optional
import logging

# Set up logging
logger = logging.getLogger(__name__)


class WorkflowReader:
    """Extract and read ComfyUI workflows.
    
    Handles reading workflows from PNG metadata and JSON files,
    and extracting information about workflow structure.
    """
    
    @staticmethod
    def extract_from_media(media_path: Union[str, Path]) -> Dict[str, Any]:
        """Extract workflow API JSON from media file metadata.
        
        ComfyUI embeds workflow data in metadata fields across various formats:
        - PNG: tEXt chunks with 'prompt'/'workflow' fields
        - WebP: XMP/EXIF metadata with custom fields
        - JPEG: EXIF metadata with custom fields  
        - TIFF: TIFF tags with custom fields
        - MP4/AVI: Custom metadata tracks (future support)
        
        This method attempts to extract workflow data from supported formats.
        
        Args:
            media_path: Path to the media file (image or video)
            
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
        
        # Get file extension to determine extraction strategy
        ext = media_path.suffix.lower()
        
        try:
            if ext in ['.png', '.apng']:
                return WorkflowReader._extract_from_png(media_path)
            elif ext in ['.webp']:
                return WorkflowReader._extract_from_webp(media_path)
            elif ext in ['.jpg', '.jpeg', '.jfif']:
                return WorkflowReader._extract_from_jpeg(media_path)
            elif ext in ['.tiff', '.tif']:
                return WorkflowReader._extract_from_tiff(media_path)
            elif ext in ['.gif']:
                return WorkflowReader._extract_from_gif(media_path)
            elif ext in ['.bmp']:
                return WorkflowReader._extract_from_bmp(media_path)
            elif ext in ['.mp4', '.avi', '.mov', '.mkv']:
                return WorkflowReader._extract_from_video(media_path)
            else:
                # Fallback: try generic PIL metadata extraction
                return WorkflowReader._extract_from_generic(media_path)
                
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
    
    @staticmethod
    def _extract_from_png(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from PNG metadata fields."""
        img = Image.open(image_path)
        
        # Try 'prompt' first (API format)
        if 'prompt' in img.info:
            return json.loads(img.info['prompt'])
        
        # Try 'workflow' (UI format)  
        if 'workflow' in img.info:
            return json.loads(img.info['workflow'])
        
        # Try other potential ComfyUI fields
        for field in ['comfyui_workflow', 'comfy_workflow', 'parameters']:
            if field in img.info:
                try:
                    return json.loads(img.info[field])
                except (json.JSONDecodeError, TypeError):
                    continue
        
        raise ValueError("No workflow data found in PNG metadata")
    
    @staticmethod
    def _extract_from_webp(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from WebP metadata."""
        img = Image.open(image_path)
        
        # WebP can store metadata in various ways
        # Check for XMP data first
        if hasattr(img, 'info'):
            # Try standard fields
            for field in ['prompt', 'workflow', 'comfyui_workflow', 'parameters']:
                if field in img.info:
                    try:
                        return json.loads(img.info[field])
                    except (json.JSONDecodeError, TypeError):
                        continue
            
            # Check XMP data if available
            if 'xmp' in img.info:
                xmp_data = img.info['xmp']
                if isinstance(xmp_data, bytes):
                    xmp_str = xmp_data.decode('utf-8', errors='ignore')
                else:
                    xmp_str = str(xmp_data)
                
                # Look for ComfyUI workflow data in XMP
                for marker in ['prompt', 'workflow', 'comfyui']:
                    if marker in xmp_str.lower():
                        # Try to extract JSON from XMP
                        try:
                            # Simple extraction - look for JSON-like patterns
                            start = xmp_str.find('{')
                            end = xmp_str.rfind('}') + 1
                            if start >= 0 and end > start:
                                potential_json = xmp_str[start:end]
                                return json.loads(potential_json)
                        except (json.JSONDecodeError, ValueError):
                            continue
        
        raise ValueError("No workflow data found in WebP metadata")
    
    @staticmethod  
    def _extract_from_jpeg(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from JPEG EXIF/metadata."""
        img = Image.open(image_path)
        
        # Check standard info fields first
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'parameters', 'comment']:
                if field in img.info:
                    try:
                        return json.loads(img.info[field])
                    except (json.JSONDecodeError, TypeError):
                        continue
        
        # Check EXIF data
        if hasattr(img, '_getexif') and img._getexif():
            exif_data = img._getexif()
            for tag_id, value in exif_data.items():
                if isinstance(value, str):
                    try:
                        # Try to parse as JSON
                        return json.loads(value)
                    except (json.JSONDecodeError, TypeError):
                        continue
        
        # Check for UserComment in EXIF (tag 37510)
        try:
            from PIL.ExifTags import TAGS
            exif = img.getexif()
            for tag_id, value in exif.items():
                tag_name = TAGS.get(tag_id, tag_id)
                if tag_name in ['UserComment', 'ImageDescription', 'Software']:
                    if isinstance(value, (str, bytes)):
                        if isinstance(value, bytes):
                            # Decode bytes, handle encoding
                            try:
                                value_str = value.decode('utf-8')
                            except UnicodeDecodeError:
                                value_str = value.decode('latin-1', errors='ignore')
                        else:
                            value_str = value
                        
                        try:
                            return json.loads(value_str)
                        except (json.JSONDecodeError, TypeError):
                            continue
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
                    try:
                        return json.loads(img.info[field])
                    except (json.JSONDecodeError, TypeError):
                        continue
        
        # Check TIFF tags
        if hasattr(img, 'tag_v2'):
            tag_dict = img.tag_v2
            for tag_id, value in tag_dict.items():
                if isinstance(value, (str, bytes)):
                    if isinstance(value, bytes):
                        try:
                            value_str = value.decode('utf-8')
                        except UnicodeDecodeError:
                            value_str = value.decode('latin-1', errors='ignore')
                    else:
                        value_str = value
                    
                    try:
                        return json.loads(value_str)
                    except (json.JSONDecodeError, TypeError):
                        continue
        
        raise ValueError("No workflow data found in TIFF metadata")
    
    @staticmethod
    def _extract_from_gif(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from GIF metadata."""
        img = Image.open(image_path)
        
        # GIF has limited metadata support
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'comment', 'parameters']:
                if field in img.info:
                    try:
                        return json.loads(img.info[field])
                    except (json.JSONDecodeError, TypeError):
                        continue
        
        raise ValueError("No workflow data found in GIF metadata")
    
    @staticmethod
    def _extract_from_bmp(image_path: Path) -> Dict[str, Any]:
        """Extract workflow from BMP metadata."""
        img = Image.open(image_path)
        
        # BMP has very limited metadata support
        if hasattr(img, 'info'):
            for field in ['prompt', 'workflow', 'parameters']:
                if field in img.info:
                    try:
                        return json.loads(img.info[field])
                    except (json.JSONDecodeError, TypeError):
                        continue
        
        raise ValueError("No workflow data found in BMP metadata")
    
    @staticmethod
    def _extract_from_video(video_path: Path) -> Dict[str, Any]:
        """Extract workflow from video metadata.
        
        Attempts to extract ComfyUI workflow data from video file metadata.
        Uses multiple approaches to find embedded workflow data.
        """
        logger.info(f"Attempting video metadata extraction from {video_path}")
        
        # Try different approaches for video metadata extraction
        approaches = [
            WorkflowReader._extract_video_with_mutagen,
            WorkflowReader._extract_video_with_ffmpeg,
            WorkflowReader._extract_video_basic
        ]
        
        for approach in approaches:
            try:
                result = approach(video_path)
                if result:
                    logger.info(f"Successfully extracted video metadata using {approach.__name__}")
                    return result
            except Exception as e:
                logger.debug(f"{approach.__name__} failed: {e}")
                continue
        
        raise ValueError(f"No workflow data found in video file {video_path}")
    
    @staticmethod
    def _extract_video_with_mutagen(video_path: Path) -> Optional[Dict[str, Any]]:
        """Try extracting video metadata using mutagen library."""
        try:
            from mutagen import File as MutagenFile
            from mutagen.id3 import ID3NoHeaderError
            
            audio_file = MutagenFile(str(video_path))
            if audio_file is None:
                return None
            
            # Check various metadata fields
            metadata_fields = ['COMM::eng', 'TXXX:COMFYUI_WORKFLOW', 'TXXX:workflow', 'TXXX:prompt']
            
            for field in metadata_fields:
                if field in audio_file:
                    value = str(audio_file[field][0])
                    try:
                        return json.loads(value)
                    except json.JSONDecodeError:
                        continue
            
            # Check for generic comment fields
            for key, value in audio_file.items():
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
    def _extract_video_with_ffmpeg(video_path: Path) -> Optional[Dict[str, Any]]:
        """Try extracting video metadata using ffmpeg subprocess."""
        import subprocess
        import re
        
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
    def _extract_video_basic(video_path: Path) -> Optional[Dict[str, Any]]:
        """Basic video metadata extraction using Python built-ins."""
        try:
            # Try reading the file as binary and look for JSON patterns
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
                            # Try to parse as JSON
                            potential_workflow = json.loads(match)
                            # Validate it looks like a ComfyUI workflow
                            if WorkflowReader._validate_workflow_structure(potential_workflow):
                                return potential_workflow
                        except json.JSONDecodeError:
                            continue
                
                return None
                
        except Exception as e:
            logger.debug(f"Basic video extraction failed: {e}")
            return None
    
    @staticmethod
    def _validate_workflow_structure(data: Any) -> bool:
        """Validate that data looks like a ComfyUI workflow."""
        if not isinstance(data, dict):
            return False
        
        # Check if it has prompt structure
        if 'prompt' in data and isinstance(data['prompt'], dict):
            return WorkflowReader._validate_nodes_structure(data['prompt'])
        
        # Check if it's a direct nodes structure
        return WorkflowReader._validate_nodes_structure(data)
    
    @staticmethod
    def _validate_nodes_structure(nodes: Dict[str, Any]) -> bool:
        """Validate that nodes look like ComfyUI workflow nodes."""
        if not isinstance(nodes, dict) or len(nodes) == 0:
            return False
        
        # Check a few nodes for ComfyUI structure
        valid_nodes = 0
        for node_id, node_data in list(nodes.items())[:3]:  # Check first 3 nodes
            if (isinstance(node_data, dict) and 
                'class_type' in node_data and 
                'inputs' in node_data):
                valid_nodes += 1
        
        return valid_nodes > 0
    
    @staticmethod
    def _extract_from_generic(media_path: Path) -> Dict[str, Any]:
        """Generic metadata extraction fallback for unknown formats."""
        try:
            img = Image.open(media_path)
            
            # Try all common metadata fields
            if hasattr(img, 'info'):
                for field in ['prompt', 'workflow', 'parameters', 'comment', 'description']:
                    if field in img.info:
                        try:
                            return json.loads(img.info[field])
                        except (json.JSONDecodeError, TypeError):
                            continue
            
            raise ValueError("No workflow data found in generic metadata extraction")
            
        except Exception as e:
            raise ValueError(f"Cannot extract metadata from {media_path.suffix} format") from e
    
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
