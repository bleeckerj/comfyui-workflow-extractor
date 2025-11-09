#!/usr/bin/env python3
"""
ComfyUI Workflow Tools - Simple Extraction Test

This script extracts the workflow from any media file and saves it
with a clear, dated filename for easy visual comparison.

Usage: python simple_extract.py <media_file>
Example: python simple_extract.py my_video.mp4
"""

import json
import sys
from pathlib import Path
from datetime import datetime

# Add src to path for imports
sys.path.insert(0, str(Path(__file__).parent / "src"))

from comfyui_workflow import WorkflowManager


def extract_and_save(input_file):
    """Extract workflow and save with dated filename."""
    
    # Input file
    media_file = Path(input_file)
    
    # Look for a reference JSON with same base name
    reference_json = media_file.parent / f"{media_file.stem}.json"
    
    if not media_file.exists():
        print(f"❌ Media file not found: {media_file}")
        return False
    
    # Generate timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # Create output filename based on input file name + timestamp
    output_name = f"{media_file.stem}_extracted_{timestamp}.json"
    
    try:
        # Extract workflow
        print(f"🎨 Extracting workflow from {media_file}")
        manager = WorkflowManager()
        workflow = manager.extract_from_media(media_file)
        
        # Save extracted workflow
        with open(output_name, 'w', encoding='utf-8') as f:
            json.dump(workflow, f, indent=2, ensure_ascii=False)
        
        print(f"✅ Extracted workflow saved to: {output_name}")
        print(f"📊 Workflow contains {len(workflow)} nodes")
        
        # Show what to compare
        if reference_json.exists():
            print(f"\n📋 For comparison:")
            print(f"   Original ComfyUI JSON: {reference_json}")
            print(f"   Extracted from media:  {output_name}")
            print(f"\n💡 Open both files in your editor to compare them visually")
        else:
            print(f"⚠️  Reference file {reference_json} not found for comparison")
        
        return True
        
    except Exception as e:
        print(f"❌ Extraction failed: {e}")
        return False


if __name__ == "__main__":
    print("🔍 ComfyUI Workflow Tools - Simple Extraction")
    print("=" * 50)
    
    # Check command line arguments
    if len(sys.argv) != 2:
        print("Usage: python simple_extract.py <media_file>")
        print("Example: python simple_extract.py my_video.mp4")
        print("         python simple_extract.py image.png")
        print("         python simple_extract.py photo.webp")
        sys.exit(1)
    
    input_file = sys.argv[1]
    success = extract_and_save(input_file)
    sys.exit(0 if success else 1)