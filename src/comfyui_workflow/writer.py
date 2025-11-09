"""Workflow writing and saving utilities."""

import json
from pathlib import Path
from typing import Dict, Any, Optional, Union


class WorkflowWriter:
    """Save ComfyUI workflows to disk.
    
    Handles saving workflow data to JSON files with
    various formatting options.
    """
    
    @staticmethod
    def save_workflow(
        workflow_data: Dict[str, Any], 
        output_path: Union[str, Path],
        indent: Optional[int] = 2
    ) -> Path:
        """Save workflow to JSON file with formatting.
        
        Creates parent directories if they don't exist.
        
        Args:
            workflow_data: The workflow dictionary to save
            output_path: Where to save the JSON file
            indent: JSON indentation level (default: 2, None for compact)
            
        Returns:
            Path object of the saved file
            
        Raises:
            OSError: If unable to create directories or write file
        """
        output_path = Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(workflow_data, f, indent=indent, ensure_ascii=False)
        
        return output_path
    
    @staticmethod
    def save_workflow_compact(
        workflow_data: Dict[str, Any], 
        output_path: Union[str, Path]
    ) -> Path:
        """Save workflow in compact format (no indentation).
        
        Useful for saving space when formatting isn't needed.
        
        Args:
            workflow_data: The workflow dictionary to save
            output_path: Where to save the JSON file
            
        Returns:
            Path object of the saved file
        """
        return WorkflowWriter.save_workflow(workflow_data, output_path, indent=None)
