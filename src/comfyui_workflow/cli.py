#!/usr/bin/env python3
"""
comfyui-workflow CLI
====================

Command-line interface for extracting ComfyUI workflows from files
and generating standalone runner scripts.

Usage:
    # Extract workflow from image
    comfyui-workflow extract image.png
    comfyui-workflow extract image.png --output workflow.json
    
    # Generate a runner script from an image
    comfyui-workflow generate-runner image.png
    comfyui-workflow generate-runner image.png --output my_runner.py
    comfyui-workflow generate-runner workflow.json --from-json
    
    # Generate with options
    comfyui-workflow generate-runner image.png --embed-source --server http://localhost:8188
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Optional

from . import WorkflowReader
from .generators import ParameterExtractor, RunnerGenerator


def cmd_extract(args: argparse.Namespace) -> int:
    """
    Extract workflow from a file.
    
    Returns:
        0 on success, 1 on failure.
    """
    input_path = Path(args.input_file)
    
    if not input_path.exists():
        print(f"Error: File not found: {input_path}", file=sys.stderr)
        return 1
    
    reader = WorkflowReader()
    
    try:
        result = reader.read(input_path)
    except Exception as e:
        print(f"Error: Failed to read workflow: {e}", file=sys.stderr)
        return 1
    
    if result is None:
        print(f"Error: No workflow found in {input_path}", file=sys.stderr)
        return 1
    
    # Determine output
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_suffix(".workflow.json")
    
    # Format output
    if args.compact:
        output_text = json.dumps(result)
    else:
        output_text = json.dumps(result, indent=2)
    
    if args.stdout:
        print(output_text)
    else:
        output_path.write_text(output_text)
        print(f"✓ Extracted workflow to: {output_path}")
    
    return 0


def cmd_generate_runner(args: argparse.Namespace) -> int:
    """
    Generate a standalone runner script from a workflow.
    
    Returns:
        0 on success, 1 on failure.
    """
    input_path = Path(args.input_file)
    
    if not input_path.exists():
        print(f"Error: File not found: {input_path}", file=sys.stderr)
        return 1
    
    # Get workflow and optionally source image
    workflow: Optional[dict] = None
    source_image_bytes: Optional[bytes] = None
    source_image_format: Optional[str] = None
    
    if args.from_json:
        # Input is a JSON workflow file
        try:
            workflow = json.loads(input_path.read_text())
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON: {e}", file=sys.stderr)
            return 1
    else:
        # Input is an image/media file - extract workflow
        reader = WorkflowReader()
        
        try:
            workflow = reader.read(input_path)
        except Exception as e:
            print(f"Error: Failed to read workflow: {e}", file=sys.stderr)
            return 1
        
        if workflow is None:
            print(f"Error: No workflow found in {input_path}", file=sys.stderr)
            return 1
        
        # Optionally embed the source image
        if args.embed_source:
            try:
                source_image_bytes = input_path.read_bytes()
                source_image_format = input_path.suffix.lstrip(".").lower()
                
                # Normalize format names
                format_map = {
                    "jpg": "jpeg",
                    "jpe": "jpeg",
                    "jfif": "jpeg",
                }
                source_image_format = format_map.get(
                    source_image_format, source_image_format
                )
            except Exception as e:
                print(f"Warning: Could not read source image: {e}", file=sys.stderr)
    
    # Determine output path
    if args.output:
        output_path = Path(args.output)
    else:
        # Generate name from input file
        safe_name = _sanitize_filename(input_path.stem)
        output_path = Path(f"{safe_name}_runner.py")
    
    # Determine workflow name
    workflow_name = args.name or input_path.stem
    
    # Generate the runner
    generator = RunnerGenerator()
    
    try:
        generator.generate_to_file(
            workflow_json=workflow,
            output_path=output_path,
            workflow_name=workflow_name,
            server_url=args.server,
            source_image_bytes=source_image_bytes,
            source_image_format=source_image_format or "png",
            include_sweep=args.sweep,
        )
        print(f"✓ Generated runner script: {output_path}")
        
        # Print summary
        extractor = ParameterExtractor()
        params = extractor.extract(workflow)
        if params:
            print(f"  → {len(params)} configurable parameters")
        if source_image_bytes:
            print(f"  → Source image embedded ({len(source_image_bytes)} bytes)")
        if args.sweep:
            print(f"  → Parameter sweep support included")
        
        return 0
        
    except Exception as e:
        print(f"Error: Failed to generate runner: {e}", file=sys.stderr)
        return 1


def cmd_list_params(args: argparse.Namespace) -> int:
    """
    List extractable parameters from a workflow.
    
    Returns:
        0 on success, 1 on failure.
    """
    input_path = Path(args.input_file)
    
    if not input_path.exists():
        print(f"Error: File not found: {input_path}", file=sys.stderr)
        return 1
    
    # Get workflow
    if args.from_json:
        try:
            workflow = json.loads(input_path.read_text())
        except json.JSONDecodeError as e:
            print(f"Error: Invalid JSON: {e}", file=sys.stderr)
            return 1
    else:
        reader = WorkflowReader()
        try:
            workflow = reader.read(input_path)
        except Exception as e:
            print(f"Error: Failed to read workflow: {e}", file=sys.stderr)
            return 1
        
        if workflow is None:
            print(f"Error: No workflow found in {input_path}", file=sys.stderr)
            return 1
    
    # Extract parameters
    extractor = ParameterExtractor()
    params = extractor.extract(workflow)
    
    if not params:
        print("No exposable parameters found in workflow.")
        return 0
    
    if args.json:
        output = [
            {
                "name": p.name,
                "node_id": p.node_id,
                "field_name": p.field_name,
                "kind": p.kind,
                "default": p.default_value,
                "description": p.description,
            }
            for p in params
        ]
        print(json.dumps(output, indent=2))
    else:
        print(f"Found {len(params)} parameters:\n")
        for p in params:
            print(f"  --{p.name}")
            print(f"      Node: {p.node_id}, Field: {p.field_name}")
            print(f"      Type: {p.kind}")
            print(f"      Default: {_truncate(str(p.default_value), 60)}")
            if p.description != p.field_name:
                print(f"      Description: {p.description}")
            print()
    
    return 0


def _sanitize_filename(name: str) -> str:
    """Convert a name to a safe filename/identifier."""
    # Replace spaces and special chars with underscores
    safe = ""
    for c in name:
        if c.isalnum():
            safe += c.lower()
        elif c in " -_":
            safe += "_"
    
    # Remove consecutive underscores
    while "__" in safe:
        safe = safe.replace("__", "_")
    
    # Ensure doesn't start with number
    if safe and safe[0].isdigit():
        safe = "workflow_" + safe
    
    return safe or "workflow"


def _truncate(text: str, max_len: int) -> str:
    """Truncate text to max length with ellipsis."""
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def build_parser() -> argparse.ArgumentParser:
    """Build the main argument parser."""
    parser = argparse.ArgumentParser(
        prog="comfyui-workflow",
        description="Extract ComfyUI workflows and generate runner scripts",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    
    subparsers = parser.add_subparsers(dest="command", help="Available commands")
    
    # -------------------------------------------------------------------------
    # extract command
    # -------------------------------------------------------------------------
    extract_parser = subparsers.add_parser(
        "extract",
        help="Extract workflow from an image/media file",
        description="Extract embedded ComfyUI workflow from image, video, or audio files.",
    )
    extract_parser.add_argument(
        "input_file",
        help="Input file (image, video, audio, or latent)",
    )
    extract_parser.add_argument(
        "-o", "--output",
        help="Output JSON file path (default: <input>.workflow.json)",
    )
    extract_parser.add_argument(
        "--stdout",
        action="store_true",
        help="Print to stdout instead of saving to file",
    )
    extract_parser.add_argument(
        "--compact",
        action="store_true",
        help="Output compact JSON (no indentation)",
    )
    extract_parser.set_defaults(func=cmd_extract)
    
    # -------------------------------------------------------------------------
    # generate-runner command
    # -------------------------------------------------------------------------
    runner_parser = subparsers.add_parser(
        "generate-runner",
        help="Generate a standalone Python runner script",
        description=(
            "Generate a standalone Python script that runs the workflow "
            "against a ComfyUI server."
        ),
    )
    runner_parser.add_argument(
        "input_file",
        help="Input file (image/media with embedded workflow, or JSON workflow)",
    )
    runner_parser.add_argument(
        "-o", "--output",
        help="Output Python script path (default: <name>_runner.py)",
    )
    runner_parser.add_argument(
        "--from-json",
        action="store_true",
        help="Treat input as a JSON workflow file instead of extracting",
    )
    runner_parser.add_argument(
        "--name",
        help="Workflow name for the script (default: input filename)",
    )
    runner_parser.add_argument(
        "--server",
        default="http://127.0.0.1:8188",
        help="Default ComfyUI server URL (default: http://127.0.0.1:8188)",
    )
    runner_parser.add_argument(
        "--embed-source",
        action="store_true",
        help="Embed the source image in the generated script",
    )
    runner_parser.add_argument(
        "--sweep",
        action="store_true",
        help="Include parameter sweep functionality",
    )
    runner_parser.set_defaults(func=cmd_generate_runner)
    
    # -------------------------------------------------------------------------
    # list-params command
    # -------------------------------------------------------------------------
    params_parser = subparsers.add_parser(
        "list-params",
        help="List extractable parameters from a workflow",
        description="Show all parameters that can be configured in a runner script.",
    )
    params_parser.add_argument(
        "input_file",
        help="Input file (image/media with embedded workflow, or JSON workflow)",
    )
    params_parser.add_argument(
        "--from-json",
        action="store_true",
        help="Treat input as a JSON workflow file instead of extracting",
    )
    params_parser.add_argument(
        "--json",
        action="store_true",
        help="Output as JSON instead of formatted text",
    )
    params_parser.set_defaults(func=cmd_list_params)
    
    return parser


def main() -> int:
    """Main CLI entry point."""
    parser = build_parser()
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        return 1
    
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
