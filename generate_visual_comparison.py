#!/usr/bin/env python3
"""
ComfyUI Workflow Tools - Visual Comparison Generator

This script extracts workflows and creates detailed JSON files for visual comparison.
Useful for validating that extraction produces correct results.
"""

import json
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from comfyui_workflow import WorkflowManager, WorkflowReader


def create_detailed_analysis(workflow: Dict[str, Any], source: str) -> Dict[str, Any]:
    """Create detailed analysis of a workflow."""
    analysis = {
        "source": source,
        "timestamp": datetime.now().isoformat(),
        "total_nodes": len(workflow),
        "node_details": {},
        "node_types": {},
        "connections": [],
        "metadata_fields": []
    }
    
    # Analyze each node
    for node_id, node_data in workflow.items():
        if not isinstance(node_data, dict):
            continue
            
        class_type = node_data.get('class_type', 'Unknown')
        inputs = node_data.get('inputs', {})
        
        # Count node types
        analysis["node_types"][class_type] = analysis["node_types"].get(class_type, 0) + 1
        
        # Store node details
        analysis["node_details"][node_id] = {
            "class_type": class_type,
            "input_count": len(inputs),
            "has_meta": "_meta" in node_data,
            "input_types": {}
        }
        
        # Analyze inputs and connections
        for input_name, input_value in inputs.items():
            input_type = type(input_value).__name__
            analysis["node_details"][node_id]["input_types"][input_name] = input_type
            
            # Track connections
            if isinstance(input_value, list) and len(input_value) == 2:
                analysis["connections"].append({
                    "from_node": str(input_value[0]),
                    "from_output": input_value[1],
                    "to_node": node_id,
                    "to_input": input_name
                })
        
        # Check for metadata fields
        if "_meta" in node_data:
            meta_fields = list(node_data["_meta"].keys())
            analysis["metadata_fields"].extend(meta_fields)
    
    # Remove duplicates and sort
    analysis["metadata_fields"] = sorted(list(set(analysis["metadata_fields"])))
    analysis["node_types"] = dict(sorted(analysis["node_types"].items()))
    
    return analysis


def generate_comparison_files():
    """Generate comprehensive comparison files."""
    print("🔍 ComfyUI Workflow Tools - Visual Comparison Generator")
    print("=" * 60)
    
    # Setup paths
    reference_path = Path("ComfyUI_00017_.json")
    image_path = Path("ComfyUI_00017_.png")
    output_dir = Path("visual_comparison")
    output_dir.mkdir(exist_ok=True)
    
    if not reference_path.exists():
        print(f"❌ Reference JSON not found: {reference_path}")
        return False
    
    if not image_path.exists():
        print(f"❌ Test image not found: {image_path}")
        return False
    
    try:
        # Load reference workflow
        print(f"📖 Loading reference workflow from {reference_path}")
        with open(reference_path, 'r', encoding='utf-8') as f:
            reference = json.load(f)
        
        # Extract workflow from image
        print(f"🎨 Extracting workflow from {image_path}")
        reader = WorkflowReader()
        extracted = reader.extract_from_image(image_path)
        
        # Create timestamp for this run
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. Save reference workflow (prettified)
        ref_file = output_dir / f"01_reference_workflow_{timestamp}.json"
        with open(ref_file, 'w', encoding='utf-8') as f:
            json.dump(reference, f, indent=2, ensure_ascii=False, sort_keys=True)
        
        # 2. Save extracted workflow (prettified)
        ext_file = output_dir / f"02_extracted_workflow_{timestamp}.json"
        with open(ext_file, 'w', encoding='utf-8') as f:
            json.dump(extracted, f, indent=2, ensure_ascii=False, sort_keys=True)
        
        # 3. Create detailed analysis of reference
        ref_analysis = create_detailed_analysis(reference, f"Reference JSON ({reference_path})")
        ref_analysis_file = output_dir / f"03_reference_analysis_{timestamp}.json"
        with open(ref_analysis_file, 'w', encoding='utf-8') as f:
            json.dump(ref_analysis, f, indent=2, ensure_ascii=False)
        
        # 4. Create detailed analysis of extracted
        ext_analysis = create_detailed_analysis(extracted, f"Extracted from PNG ({image_path})")
        ext_analysis_file = output_dir / f"04_extracted_analysis_{timestamp}.json"
        with open(ext_analysis_file, 'w', encoding='utf-8') as f:
            json.dump(ext_analysis, f, indent=2, ensure_ascii=False)
        
        # 5. Create comparison summary
        comparison = {
            "comparison_info": {
                "timestamp": datetime.now().isoformat(),
                "reference_source": str(reference_path),
                "extracted_source": str(image_path),
                "tool_version": "0.2.0"
            },
            "high_level_comparison": {
                "reference_nodes": len(reference),
                "extracted_nodes": len(extracted),
                "nodes_match": len(reference) == len(extracted),
                "reference_json_size": len(json.dumps(reference)),
                "extracted_json_size": len(json.dumps(extracted))
            },
            "node_type_comparison": {
                "reference_types": ref_analysis["node_types"],
                "extracted_types": ext_analysis["node_types"],
                "types_match": ref_analysis["node_types"] == ext_analysis["node_types"]
            },
            "connection_comparison": {
                "reference_connections": len(ref_analysis["connections"]),
                "extracted_connections": len(ext_analysis["connections"]),
                "connections_match": len(ref_analysis["connections"]) == len(ext_analysis["connections"])
            },
            "structural_validation": {
                "all_nodes_present": set(reference.keys()) == set(extracted.keys()),
                "missing_in_extracted": list(set(reference.keys()) - set(extracted.keys())),
                "extra_in_extracted": list(set(extracted.keys()) - set(reference.keys()))
            }
        }
        
        # Detailed field-by-field comparison
        field_differences = []
        for node_id in reference.keys():
            if node_id not in extracted:
                field_differences.append(f"Node {node_id}: missing in extracted")
                continue
                
            ref_node = reference[node_id]
            ext_node = extracted[node_id]
            
            # Compare class_type
            if ref_node.get('class_type') != ext_node.get('class_type'):
                field_differences.append(f"Node {node_id}: class_type differs")
            
            # Compare inputs
            ref_inputs = ref_node.get('inputs', {})
            ext_inputs = ext_node.get('inputs', {})
            
            for input_name, ref_value in ref_inputs.items():
                if input_name not in ext_inputs:
                    field_differences.append(f"Node {node_id}.inputs.{input_name}: missing in extracted")
                elif ref_value != ext_inputs[input_name]:
                    field_differences.append(f"Node {node_id}.inputs.{input_name}: {ref_value} != {ext_inputs[input_name]}")
            
            for input_name in ext_inputs:
                if input_name not in ref_inputs:
                    field_differences.append(f"Node {node_id}.inputs.{input_name}: extra in extracted")
        
        comparison["field_differences"] = field_differences[:50]  # Limit to first 50
        comparison["total_field_differences"] = len(field_differences)
        
        comparison_file = output_dir / f"05_comparison_summary_{timestamp}.json"
        with open(comparison_file, 'w', encoding='utf-8') as f:
            json.dump(comparison, f, indent=2, ensure_ascii=False)
        
        # 6. Create a simple side-by-side comparison (first few nodes)
        sidebyside = {
            "note": "Side-by-side comparison of first 3 nodes for easy visual inspection",
            "nodes": {}
        }
        
        for i, node_id in enumerate(sorted(reference.keys())[:3]):
            sidebyside["nodes"][node_id] = {
                "reference": reference.get(node_id, "MISSING"),
                "extracted": extracted.get(node_id, "MISSING")
            }
        
        sidebyside_file = output_dir / f"06_sidebyside_sample_{timestamp}.json"
        with open(sidebyside_file, 'w', encoding='utf-8') as f:
            json.dump(sidebyside, f, indent=2, ensure_ascii=False)
        
        # Print summary
        print(f"\n✅ Comparison files generated in {output_dir}/:")
        print(f"   📄 01_reference_workflow_{timestamp}.json - Original ComfyUI JSON")
        print(f"   📄 02_extracted_workflow_{timestamp}.json - Extracted from PNG")
        print(f"   📊 03_reference_analysis_{timestamp}.json - Reference analysis")
        print(f"   📊 04_extracted_analysis_{timestamp}.json - Extracted analysis")
        print(f"   📋 05_comparison_summary_{timestamp}.json - Detailed comparison")
        print(f"   👀 06_sidebyside_sample_{timestamp}.json - Visual side-by-side")
        
        # Print quick summary
        print(f"\n🔍 Quick Summary:")
        print(f"   Reference nodes: {len(reference)}")
        print(f"   Extracted nodes: {len(extracted)}")
        print(f"   Nodes match: {'✅' if len(reference) == len(extracted) else '❌'}")
        print(f"   Node types match: {'✅' if ref_analysis['node_types'] == ext_analysis['node_types'] else '❌'}")
        print(f"   Field differences: {len(field_differences)}")
        
        if len(field_differences) == 0:
            print(f"   🎉 PERFECT MATCH! No differences found.")
        elif len(field_differences) < 10:
            print(f"   ⚠️  Minor differences found (likely dynamic values)")
        else:
            print(f"   ⚠️  Multiple differences found - check comparison files")
        
        return True
        
    except Exception as e:
        print(f"❌ Error generating comparison files: {e}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = generate_comparison_files()
    sys.exit(0 if success else 1)