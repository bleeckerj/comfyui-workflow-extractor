"""Runner script generator.

Generates standalone Python scripts for running ComfyUI workflows.
The generated scripts are self-contained and can execute workflows
against any ComfyUI server.
"""

import base64
import json
import re
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from jinja2 import Environment, PackageLoader, select_autoescape

from .parameters import ParameterExtractor, ParameterMapping


class RunnerGenerator:
    """Generate standalone Python runner scripts from workflows.
    
    The generated scripts include:
    - Embedded workflow JSON
    - Optional embedded source image (base64)
    - CLI argument parsing for workflow parameters
    - Parameter sweep functionality
    - Multiple output display methods (browser, terminal ASCII, file)
    
    Example:
        >>> generator = RunnerGenerator()
        >>> script = generator.generate(
        ...     workflow_json=workflow,
        ...     workflow_name="my_workflow",
        ...     source_image_path="source.png"
        ... )
        >>> Path("my_workflow_runner.py").write_text(script)
    """

    def __init__(self):
        """Initialize the runner generator with Jinja2 environment."""
        self.env = Environment(
            loader=PackageLoader("comfyui_workflow", "generators/templates"),
            trim_blocks=True,
            lstrip_blocks=True,
            autoescape=select_autoescape(default=False),
        )
        
        # Add custom filter for Python literal conversion
        self.env.filters['topython'] = self._to_python_value
        
        self.param_extractor = ParameterExtractor()

    @staticmethod
    def _to_python_value(value: Any) -> str:
        """Convert a value to a Python literal string.
        
        Unlike tojson, this produces True/False/None instead of true/false/null.
        """
        if value is None:
            return "None"
        if isinstance(value, bool):
            return "True" if value else "False"
        if isinstance(value, str):
            return repr(value)
        if isinstance(value, (int, float)):
            return repr(value)
        if isinstance(value, (list, dict)):
            import pprint
            return pprint.pformat(value, indent=2, width=80)
        return repr(value)

    def generate(
        self,
        workflow_json: Dict[str, Any],
        workflow_name: str = "workflow",
        parameters: Optional[List[ParameterMapping]] = None,
        server_url: str = "http://127.0.0.1:8188",
        source_image_path: Optional[Union[str, Path]] = None,
        source_image_bytes: Optional[bytes] = None,
        source_image_format: str = "png",
        include_sweep: bool = True,
    ) -> str:
        """Generate a standalone Python runner script.
        
        Args:
            workflow_json: The ComfyUI workflow/prompt JSON (API format)
            workflow_name: Human-readable name for the workflow
            parameters: List of parameters to expose as CLI args.
                       If None, auto-extracts from workflow.
            server_url: Default ComfyUI server URL
            source_image_path: Path to source image to embed (optional)
            source_image_bytes: Raw bytes of source image (alternative to path)
            source_image_format: Image format (png, jpg, webp, etc.)
            include_sweep: Whether to include parameter sweep functionality
            
        Returns:
            Complete Python script as a string
        """
        # Auto-extract parameters if not provided
        if parameters is None:
            parameters = self.param_extractor.extract(workflow_json)

        # Handle source image
        source_image_base64 = None
        if source_image_path:
            source_image_path = Path(source_image_path)
            if source_image_path.exists():
                source_image_bytes = source_image_path.read_bytes()
                source_image_format = source_image_path.suffix.lstrip('.').lower()
                if source_image_format == 'jpg':
                    source_image_format = 'jpeg'
        
        if source_image_bytes:
            source_image_base64 = base64.b64encode(source_image_bytes).decode('ascii')

        # Sanitize workflow name for use in filename
        safe_name = self._sanitize_filename(workflow_name)

        # Convert workflow to Python-compatible literal string
        # JSON uses true/false/null, Python uses True/False/None
        workflow_python_literal = self._to_python_literal(workflow_json)

        # Render template
        template = self.env.get_template("standalone_runner.py.j2")
        
        script = template.render(
            workflow_json=workflow_python_literal,
            workflow_name=workflow_name,
            safe_name=safe_name,
            parameters=[p.to_dict() for p in parameters],
            server_url=server_url,
            include_sweep=include_sweep,
            source_image_base64=source_image_base64,
            source_image_format=source_image_format,
        )

        return script

    def _to_python_literal(self, obj: Any, indent: int = 0) -> str:
        """Convert a Python object to a valid Python literal string.
        
        Unlike json.dumps(), this produces Python syntax (True/False/None)
        instead of JSON syntax (true/false/null).
        """
        import pprint
        return pprint.pformat(obj, indent=2, width=100)

    def generate_to_file(
        self,
        workflow_json: Dict[str, Any],
        output_path: Union[str, Path],
        workflow_name: Optional[str] = None,
        **kwargs,
    ) -> Path:
        """Generate a runner script and save it to a file.
        
        Args:
            workflow_json: The ComfyUI workflow/prompt JSON
            output_path: Where to save the generated script
            workflow_name: Name for the workflow. If None, derived from output_path.
            **kwargs: Additional arguments passed to generate()
            
        Returns:
            Path to the generated script file
        """
        output_path = Path(output_path)
        
        if workflow_name is None:
            workflow_name = output_path.stem.replace('_runner', '').replace('_', ' ').title()
        
        script = self.generate(workflow_json, workflow_name, **kwargs)
        
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(script, encoding='utf-8')
        
        # Make executable on Unix
        try:
            output_path.chmod(output_path.stat().st_mode | 0o111)
        except (OSError, AttributeError):
            pass  # Windows or permission issue
        
        return output_path

    def _sanitize_filename(self, name: str) -> str:
        """Create a safe filename from a workflow name."""
        safe = re.sub(r"[^a-zA-Z0-9]+", "_", name)
        safe = safe.strip("_").lower()
        return safe or "workflow"
