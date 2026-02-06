"""Parameter extraction from ComfyUI workflows.

Identifies configurable parameters in workflows that can be exposed
as command-line arguments in generated runner scripts.
"""

import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


# Semantic kinds that should be exposed as CLI arguments
EXPOSABLE_KINDS = {"number", "text", "boolean"}

# Fields commonly useful for parameter sweeping, with priority scores
PRIORITY_FIELDS = {
    "seed": 100,
    "steps": 90,
    "cfg": 80,
    "denoise": 70,
    "width": 60,
    "height": 60,
    "batch_size": 50,
    "text": 40,
    "prompt": 40,
    "negative": 30,
    "sampler_name": 25,
    "scheduler": 25,
}


@dataclass
class ParameterMapping:
    """Represents a workflow parameter that can be controlled via CLI.
    
    Attributes:
        name: CLI-friendly parameter name (e.g., "seed", "positive_prompt")
        node_id: The node ID in the workflow where this parameter lives
        field_name: The input field name within the node
        kind: Parameter type ("number", "text", "boolean")
        default_value: The current value in the workflow
        node_type: The ComfyUI node class type
        description: Human-readable description
    """
    name: str
    node_id: str
    field_name: str
    kind: str
    default_value: Any
    node_type: str = ""
    description: str = ""

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for template rendering."""
        return {
            "name": self.name,
            "node_id": self.node_id,
            "field_name": self.field_name,
            "kind": self.kind,
            "default_value": self.default_value,
            "node_type": self.node_type,
            "description": self.description,
        }


class ParameterExtractor:
    """Extract configurable parameters from ComfyUI workflows.
    
    Analyzes workflow structure to identify parameters suitable for
    CLI exposure, such as seeds, step counts, prompts, etc.
    
    Example:
        >>> extractor = ParameterExtractor()
        >>> params = extractor.extract(workflow_json)
        >>> for p in params:
        ...     print(f"{p.name}: {p.default_value}")
    """

    def __init__(self, semantics: Optional[Dict[str, Any]] = None):
        """Initialize the parameter extractor.
        
        Args:
            semantics: Optional node_field_semantics data for type hints.
                       Maps node types to field metadata.
        """
        self.semantics = semantics or {}

    def extract(self, workflow_json: Dict[str, Any]) -> List[ParameterMapping]:
        """Extract configurable parameters from a workflow.
        
        Args:
            workflow_json: The ComfyUI workflow/prompt JSON (API format)
            
        Returns:
            List of ParameterMapping objects, sorted by priority
        """
        parameters: List[ParameterMapping] = []
        name_counts: Dict[str, int] = {}

        for node_id, node_data in workflow_json.items():
            if not isinstance(node_data, dict):
                continue

            node_type = node_data.get("class_type", "")
            inputs = node_data.get("inputs", {})
            node_semantics = self.semantics.get(node_type, {})

            for field_name, field_value in inputs.items():
                # Skip linked inputs (arrays indicate connections)
                if isinstance(field_value, list):
                    continue

                # Determine the kind from semantics or infer from value
                field_semantics = node_semantics.get(field_name, {})
                kind = field_semantics.get("kind", self._infer_kind(field_value))

                # Only expose simple types
                if kind not in EXPOSABLE_KINDS:
                    continue

                # Generate a unique, CLI-friendly name
                base_name = self._make_cli_name(field_name, node_type)
                if base_name in name_counts:
                    name_counts[base_name] += 1
                    unique_name = f"{base_name}_{name_counts[base_name]}"
                else:
                    name_counts[base_name] = 1
                    unique_name = base_name

                param = ParameterMapping(
                    name=unique_name,
                    node_id=node_id,
                    field_name=field_name,
                    kind=kind,
                    default_value=field_value,
                    node_type=node_type,
                    description=f"{node_type}.{field_name}",
                )
                parameters.append(param)

        # Sort by priority (common sweep params first)
        parameters.sort(key=lambda p: (-PRIORITY_FIELDS.get(p.field_name, 0), p.name))

        return parameters

    def _infer_kind(self, value: Any) -> str:
        """Infer the parameter kind from its value."""
        if isinstance(value, bool):
            return "boolean"
        if isinstance(value, (int, float)):
            return "number"
        if isinstance(value, str):
            return "text"
        return "unknown"

    def _make_cli_name(self, field_name: str, node_type: str) -> str:
        """Create a CLI-friendly parameter name.
        
        Examples:
            "seed" -> "seed"
            "text" (CLIPTextEncode) -> "positive_prompt" or "negative_prompt"
            "cfg" -> "cfg"
        """
        # Special handling for common ambiguous names
        if field_name == "text" and "CLIP" in node_type:
            if "Negative" in node_type or "negative" in node_type.lower():
                return "negative_prompt"
            return "positive_prompt"

        # Convert camelCase to snake_case
        name = re.sub(r"([a-z])([A-Z])", r"\1_\2", field_name).lower()
        # Replace spaces and special chars with underscores
        name = re.sub(r"[^a-z0-9]+", "_", name)
        # Remove leading/trailing underscores
        name = name.strip("_")

        return name or "param"
