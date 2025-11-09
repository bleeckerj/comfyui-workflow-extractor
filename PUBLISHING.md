# Publishing to PyPI

When you're ready to publish this package to PyPI for easier installation, follow these steps:

## Prerequisites

1. **Create PyPI Account**: Register at https://pypi.org/account/register/
2. **Install Build Tools**:
   ```bash
   pip install build twine
   ```

## Publishing Steps

### 1. Update Package Metadata
Edit `pyproject.toml` to update:
- Author name and email
- Repository URLs
- Version number
- Description

### 2. Build the Package
```bash
# Clean previous builds
rm -rf dist/ build/ *.egg-info/

# Build the package
python -m build
```

### 3. Upload to PyPI (Test First)
```bash
# Upload to Test PyPI first
twine upload --repository testpypi dist/*

# Test installation from Test PyPI
pip install --index-url https://test.pypi.org/simple/ comfyui-workflow-tools

# If everything works, upload to real PyPI
twine upload dist/*
```

### 4. Update Documentation
Once published, update all documentation to use:
```bash
pip install comfyui-workflow-tools
```

## Version Management

For version updates:
1. Update version in `pyproject.toml`
2. Create git tag: `git tag v0.3.0`
3. Push tags: `git push --tags`
4. Rebuild and upload new version

## Automated Publishing (GitHub Actions)

Consider setting up GitHub Actions for automatic publishing on tag creation:

```yaml
# .github/workflows/publish.yml
name: Publish to PyPI

on:
  push:
    tags:
      - 'v*'

jobs:
  publish:
    runs-on: ubuntu-latest
    steps:
    - uses: actions/checkout@v3
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.8'
    - name: Install dependencies
      run: |
        pip install build twine
    - name: Build package
      run: python -m build
    - name: Publish to PyPI
      env:
        TWINE_USERNAME: __token__
        TWINE_PASSWORD: ${{ secrets.PYPI_API_TOKEN }}
      run: twine upload dist/*
```