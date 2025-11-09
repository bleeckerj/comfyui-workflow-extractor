"""Main workflow manager interface."""

from pathlib import Path
from typing import Dict, Any, Union
from .reader import WorkflowReader
from .writer import WorkflowWriter


class WorkflowManager:
    """Main interface for workflow operations.
    
    Provides a unified API for extracting workflows from images,
    saving them to JSON files, and loading them back.
    
    Example:
        >>> manager = WorkflowManager()
        >>> workflow = manager.extract_from_image("output.png")
        >>> manager.save_workflow(workflow, "workflows/my_workflow.json")
        >>> loaded = manager.load_workflow("workflows/my_workflow.json")
    """
    
    def __init__(self) -> None:
        """Initialize the workflow manager."""
        self.reader = WorkflowReader()
        self.writer = WorkflowWriter()
    
    def extract_from_image(self, image_path: Union[str, Path]) -> Dict[str, Any]:
        """Extract workflow from ComfyUI generated image.
        
        Args:
            image_path: Path to the image file (PNG, WebP, JPEG, etc.)
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            ValueError: If no workflow data found in image
            FileNotFoundError: If image file doesn't exist
        """
        return self.reader.extract_from_image(image_path)
    
    def extract_from_media(self, media_path: Union[str, Path]) -> Dict[str, Any]:
        """Extract workflow from ComfyUI generated media file.
        
        Supports multiple formats: PNG, WebP, JPEG, TIFF, GIF, BMP, and more.
        
        Args:
            media_path: Path to the media file
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            ValueError: If no workflow data found in media file
            FileNotFoundError: If media file doesn't exist
        """
        return self.reader.extract_from_media(media_path)
    
    def save_workflow(
        self, 
        workflow_data: Dict[str, Any], 
        output_path: Union[str, Path],
        indent: int = 2
    ) -> Path:
        """Save workflow to JSON file.
        
        Args:
            workflow_data: The workflow dictionary to save
            output_path: Where to save the JSON file
            indent: JSON indentation level (default: 2)
            
        Returns:
            Path object of the saved file
        """
        return self.writer.save_workflow(workflow_data, output_path, indent)
    
    def load_workflow(self, json_path: Union[str, Path]) -> Dict[str, Any]:
        """Load workflow from JSON file.
        
        Args:
            json_path: Path to the JSON workflow file
            
        Returns:
            Dictionary containing the workflow data
            
        Raises:
            FileNotFoundError: If JSON file doesn't exist
            json.JSONDecodeError: If file contains invalid JSON
        """
        return self.reader.load_workflow(json_path)
    
    def get_workflow_info(self, workflow_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get metadata about the workflow.
        
        Args:
            workflow_data: The workflow dictionary
            
        Returns:
            Dictionary with workflow metadata (node_count, nodes, etc.)
        """
        return self.reader.get_workflow_info(workflow_data)
