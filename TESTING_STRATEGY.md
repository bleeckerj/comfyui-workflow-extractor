# ComfyUI Workflow Tools - Testing Strategy

## Overview

This document outlines a comprehensive testing strategy to validate that the `comfyui-workflow-tools` package produces **perfect matches** with ComfyUI's native API JSON output.

## Test Files Available

- `ComfyUI_00017_.png` - Genuine ComfyUI-generated image with embedded workflow metadata
- `ComfyUI_00017_.json` - Genuine ComfyUI API JSON for the same workflow (ground truth)

## Testing Goals

1. **Perfect Match Validation**: Ensure extracted JSON is byte-for-byte identical to ComfyUI's output
2. **Structure Validation**: Verify the workflow follows ComfyUI's API JSON format
3. **Roundtrip Integrity**: Confirm save/load cycles preserve data exactly
4. **Error Handling**: Test proper behavior with invalid inputs
5. **API Consistency**: Validate all components work together correctly

## Testing Phases

### Phase 1: Quick Validation (Standard Library Only)

**File**: `simple_validation_test.py`

Run this first to verify basic functionality:

```bash
python simple_validation_test.py
```

**Tests included**:
1. ✅ Basic workflow extraction from PNG
2. ✅ Perfect match comparison with reference JSON
3. ✅ Save/load roundtrip preservation
4. ✅ Workflow metadata extraction
5. ✅ WorkflowManager API integration
6. ✅ Detailed workflow analysis

**Expected Output**: All 6 tests should pass with "PERFECT MATCH" confirmation.

### Phase 2: Comprehensive Validation (with Dependencies)

**File**: `test_validation_plan.py`

Install additional dependencies for deep validation:

```bash
pip install pytest deepdiff
python test_validation_plan.py
```

**Advanced tests**:
- Deep diff comparison using `deepdiff` library
- Comprehensive node structure validation
- Connection graph validation
- JSON formatting consistency tests
- Error handling edge cases

### Phase 3: Manual Verification

**Visual Inspection Checklist**:

1. **Examine the JSON structure**:
   ```bash
   python -c "
   from comfyui_workflow import WorkflowReader
   import json
   
   reader = WorkflowReader()
   workflow = reader.extract_from_image('ComfyUI_00017_.png')
   print(json.dumps(workflow, indent=2)[:500])
   "
   ```

2. **Compare file sizes**:
   ```bash
   python -c "
   import json
   from comfyui_workflow import WorkflowReader
   
   # Reference size
   with open('ComfyUI_00017_.json') as f:
       ref = json.load(f)
   
   # Extracted size
   reader = WorkflowReader()
   ext = reader.extract_from_image('ComfyUI_00017_.png')
   
   print(f'Reference: {len(json.dumps(ref))} bytes')
   print(f'Extracted: {len(json.dumps(ext))} bytes')
   print(f'Match: {json.dumps(ref) == json.dumps(ext)}')
   "
   ```

3. **Validate node connections**:
   ```bash
   python -c "
   from comfyui_workflow import WorkflowReader
   
   reader = WorkflowReader()
   workflow = reader.extract_from_image('ComfyUI_00017_.png')
   
   connections = []
   for node_id, node in workflow.items():
       for input_name, input_val in node.get('inputs', {}).items():
           if isinstance(input_val, list) and len(input_val) == 2:
               connections.append(f'{input_val[0]} -> {node_id}')
   
   print(f'Total connections: {len(connections)}')
   for conn in connections[:5]:
       print(f'  {conn}')
   "
   ```

## Expected Results

### Perfect Match Criteria

The extracted workflow should match the reference JSON exactly:

1. **Identical JSON serialization**: `json.dumps(extracted) == json.dumps(reference)`
2. **Same node count**: Both should have the same number of workflow nodes
3. **Identical node IDs**: All node identifiers should match
4. **Same class types**: All node types should be identical
5. **Identical input values**: All input parameters and connections should match
6. **Preserved metadata**: `_meta` fields should be identical

### Validation Checklist

- [ ] `simple_validation_test.py` passes all 6 tests
- [ ] "PERFECT MATCH!" message displayed
- [ ] No differences in deep comparison
- [ ] Roundtrip preservation works
- [ ] WorkflowManager API functions correctly
- [ ] Workflow metadata extraction accurate
- [ ] Node structure validation passes
- [ ] Error handling works for invalid inputs

## Troubleshooting Common Issues

### Issue 1: Metadata Field Mismatch

**Problem**: Workflow extracted from different metadata field than expected

**Solution**: Check which field contains the data:
```python
from PIL import Image
img = Image.open('ComfyUI_00017_.png')
print("Available metadata fields:", list(img.info.keys()))
```

**Expected fields**: `prompt`, `workflow`, or both

### Issue 2: JSON Structure Differences

**Problem**: Extracted JSON structure doesn't match reference

**Investigation**:
```python
import json
from comfyui_workflow import WorkflowReader

# Load both
with open('ComfyUI_00017_.json') as f:
    reference = json.load(f)

reader = WorkflowReader()
extracted = reader.extract_from_image('ComfyUI_00017_.png')

# Compare keys
print("Reference keys:", sorted(reference.keys()))
print("Extracted keys:", sorted(extracted.keys()))

# Compare first node
first_key = list(reference.keys())[0]
print("Reference first node:", reference[first_key])
print("Extracted first node:", extracted[first_key])
```

### Issue 3: Reader Logic Issues

**Problem**: `get_workflow_info()` expects different format

**Check**: The reader might expect a wrapper format:
```python
# Current implementation expects:
workflow_data = {'prompt': extracted_workflow}
info = reader.get_workflow_info(workflow_data)

# Not just:
info = reader.get_workflow_info(extracted_workflow)
```

## Success Metrics

### Complete Success
- ✅ All tests pass
- ✅ Perfect JSON match confirmed
- ✅ Roundtrip preservation verified
- ✅ No structural differences detected

### Partial Success (Needs Investigation)
- ⚠️ Most tests pass but minor differences found
- ⚠️ Structure valid but formatting differences
- ⚠️ Roundtrip works but metadata extraction issues

### Failure (Needs Fixes)
- ❌ Major structural differences
- ❌ Extraction fails completely
- ❌ Roundtrip corrupts data
- ❌ Invalid JSON output

## Next Steps After Validation

### If Tests Pass
1. Run the comprehensive test suite with additional test images
2. Add the validation tests to CI/CD pipeline
3. Document the validation process in README
4. Consider adding property-based testing

### If Tests Fail
1. Analyze the specific differences found
2. Check PNG metadata extraction logic
3. Verify JSON serialization/deserialization
4. Review workflow format handling
5. Test with additional ComfyUI-generated images

## Automated Testing Setup

To run these tests automatically:

```bash
# Quick test
python simple_validation_test.py

# Comprehensive test (if dependencies available)
pip install pytest deepdiff
python -m pytest test_validation_plan.py -v

# Or run as script
python test_validation_plan.py
```

## Conclusion

This testing strategy provides multiple layers of validation to ensure your `comfyui-workflow-tools` package produces output that is **perfectly identical** to ComfyUI's native API JSON format. The combination of simple and comprehensive tests should give you complete confidence in the accuracy of your implementation.

Run the simple validation test first - if it shows "PERFECT MATCH!", your implementation is working correctly!