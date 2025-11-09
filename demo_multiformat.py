#!/usr/bin/env python3
"""
ComfyUI Workflow Tools - Multi-Format Demo

This script demonstrates the enhanced multi-format capabilities.
Run this to see how the package now works with various media formats.
"""

import sys
from pathlib import Path

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from comfyui_workflow import WorkflowManager, get_supported_formats

def main():
    print("🎨 ComfyUI Workflow Tools - Multi-Format Demo")
    print("=" * 60)
    
    # Show supported formats
    formats = get_supported_formats()
    print("\n📋 Supported Formats:")
    print(f"   Images: {', '.join(formats['images'])}")
    print(f"   Videos (future): {', '.join(formats['videos_future'])}")
    
    # Initialize manager
    manager = WorkflowManager()
    print(f"\n✨ Initialized WorkflowManager")
    
    # Test with the sample PNG file
    test_file = Path("ComfyUI_00017_.png")
    if test_file.exists():
        print(f"\n🔍 Testing with sample file: {test_file.name}")
        
        try:
            # Use new multi-format method
            workflow = manager.extract_from_media(test_file)
            print(f"✅ Successfully extracted workflow!")
            print(f"   Format: {test_file.suffix.upper()}")
            print(f"   Nodes: {len(workflow)}")
            
            # Show node types
            node_types = set()
            for node_data in workflow.values():
                if isinstance(node_data, dict) and 'class_type' in node_data:
                    node_types.add(node_data['class_type'])
            
            print(f"   Node types: {len(node_types)}")
            print(f"   Sample types: {', '.join(sorted(list(node_types))[:5])}...")
            
            # Demonstrate backward compatibility
            workflow_legacy = manager.extract_from_image(test_file)
            if workflow == workflow_legacy:
                print("✅ Backward compatibility confirmed!")
            
        except Exception as e:
            print(f"❌ Error: {e}")
    
    else:
        print(f"\n⚠️  Sample file {test_file.name} not found")
        print("   Place a ComfyUI-generated image in this directory to test")
    
    # Show example usage
    print(f"\n📖 Example Usage:")
    print("""
    from comfyui_workflow import WorkflowManager
    
    manager = WorkflowManager()
    
    # New multi-format method (recommended)
    workflow = manager.extract_from_media("image.webp")  
    
    # Legacy method (still works, supports all formats)
    workflow = manager.extract_from_image("image.jpg")
    
    # Batch process multiple formats
    formats = ["*.png", "*.webp", "*.jpg", "*.tiff"]
    for pattern in formats:
        for file in Path(".").glob(pattern):
            try:
                wf = manager.extract_from_media(file)
                print(f"✅ {file.name}: {len(wf)} nodes")
            except ValueError:
                print(f"⚠️  {file.name}: No workflow")
    """)
    
    print("\n🎉 Multi-format support is ready!")
    print("   Your code can now extract workflows from PNG, WebP, JPEG, TIFF, GIF, and BMP files!")

if __name__ == "__main__":
    main()