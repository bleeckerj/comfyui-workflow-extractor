"""Vector format workflow extractors.

Handles extraction from: SVG.
"""

import json
import logging
import re
from pathlib import Path
from typing import Any, Dict

from .base import BaseExtractor

logger = logging.getLogger(__name__)


class VectorExtractor(BaseExtractor):
    """Extract workflow data from vector image formats."""
    
    SUPPORTED_EXTENSIONS = ['.svg']
    
    @staticmethod
    def extract(file_path: Path) -> Dict[str, Any]:
        """Extract workflow from SVG metadata.
        
        ComfyUI stores metadata in SVG files within a <metadata> element
        containing a CDATA section with JSON data.
        
        Format:
        <metadata>
            <![CDATA[
        {"prompt": {...}, "workflow": {...}}
            ]]>
        </metadata>
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                svg_content = f.read()
            
            # Look for metadata element with CDATA
            metadata_pattern = r'<metadata[^>]*>\s*<!\[CDATA\[(.*?)\]\]>\s*</metadata>'
            match = re.search(metadata_pattern, svg_content, re.DOTALL | re.IGNORECASE)
            
            if match:
                cdata_content = match.group(1).strip()
                metadata = json.loads(cdata_content)
                
                # Extract prompt or workflow from metadata
                if 'prompt' in metadata:
                    return metadata['prompt']
                elif 'workflow' in metadata:
                    return metadata['workflow']
                else:
                    # Return the whole metadata if it looks like a workflow
                    if BaseExtractor.validate_workflow_structure(metadata):
                        return metadata
            
            # Fallback: look for JSON comment in SVG
            json_comment_pattern = r'<!--\s*ComfyUI\s*(.*?)\s*-->'
            match = re.search(json_comment_pattern, svg_content, re.DOTALL)
            if match:
                return json.loads(match.group(1))
            
            raise ValueError("No workflow data found in SVG metadata")
            
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in SVG metadata: {e}") from e
        except Exception as e:
            raise ValueError(f"Failed to extract workflow from SVG: {e}") from e
