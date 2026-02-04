"""Base extractor class with shared utilities."""

import json
import logging
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class BaseExtractor(ABC):
    """Abstract base class for format-specific extractors.
    
    Provides common validation and utility methods used by all extractors.
    """
    
    @staticmethod
    @abstractmethod
    def extract(file_path: Path) -> Dict[str, Any]:
        """Extract workflow data from a file.
        
        Args:
            file_path: Path to the file to extract from
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            ValueError: If no workflow data found
        """
        pass
    
    @staticmethod
    def validate_workflow_structure(data: Any) -> bool:
        """Validate that data looks like a ComfyUI workflow.
        
        Args:
            data: Data to validate
            
        Returns:
            True if data appears to be a valid workflow structure
        """
        if not isinstance(data, dict):
            return False
        
        # Check if it has prompt structure
        if 'prompt' in data and isinstance(data['prompt'], dict):
            return BaseExtractor._validate_nodes_structure(data['prompt'])
        
        # Check if it's a direct nodes structure
        return BaseExtractor._validate_nodes_structure(data)
    
    @staticmethod
    def _validate_nodes_structure(nodes: Dict[str, Any]) -> bool:
        """Validate that nodes look like ComfyUI workflow nodes.
        
        Args:
            nodes: Dictionary of node data
            
        Returns:
            True if at least one node has valid ComfyUI structure
        """
        if not isinstance(nodes, dict) or len(nodes) == 0:
            return False
        
        # Check a few nodes for ComfyUI structure
        valid_nodes = 0
        for node_id, node_data in list(nodes.items())[:3]:
            if (isinstance(node_data, dict) and 
                'class_type' in node_data and 
                'inputs' in node_data):
                valid_nodes += 1
        
        return valid_nodes > 0
    
    @staticmethod
    def try_parse_json(value: Any) -> Optional[Dict[str, Any]]:
        """Safely attempt to parse a value as JSON.
        
        Args:
            value: String or bytes to parse
            
        Returns:
            Parsed dictionary or None if parsing fails
        """
        if isinstance(value, bytes):
            try:
                value = value.decode('utf-8')
            except UnicodeDecodeError:
                value = value.decode('latin-1', errors='ignore')
        
        if not isinstance(value, str):
            return None
        
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return None
    
    @staticmethod
    def extract_priority_field(data: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Extract data from priority fields (prompt > workflow).
        
        Args:
            data: Dictionary that may contain 'prompt' or 'workflow' keys
            
        Returns:
            The extracted data or None
        """
        if 'prompt' in data:
            return data['prompt']
        elif 'workflow' in data:
            return data['workflow']
        
        # Return first available data
        for key, value in data.items():
            if isinstance(value, dict):
                return value
        
        return None
