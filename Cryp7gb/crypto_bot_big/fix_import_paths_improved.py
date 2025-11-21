#!/usr/bin/env python
"""
Fix Import Paths for Institutional Crypto Trading System (Improved Version)

This script fixes import paths in Python files to use the correct package structure.
It replaces 'from src.infrastructure' with 'from src.infrastructure' in all Python files.
This improved version handles encoding errors and focuses on key directories.
"""

import os
import re
import sys
from pathlib import Path

def fix_imports(file_path):
    """Fix import paths in a Python file."""
    try:
        # Try UTF-8 first
        with open(file_path, 'r', encoding='utf-8') as f:
            content = f.read()
    except UnicodeDecodeError:
        try:
            # Try Latin-1 as fallback
            with open(file_path, 'r', encoding='latin-1') as f:
                content = f.read()
        except Exception as e:
            print(f"Error reading {file_path}: {e}")
            return False
    
    # Replace 'from src.infrastructure' with 'from src.infrastructure'
    modified_content = re.sub(
        r'from\s+infrastructure\b', 
        'from src.infrastructure', 
        content
    )
    
    # Replace 'import src.infrastructure' with 'import src.infrastructure'
    modified_content = re.sub(
        r'import\s+infrastructure\b', 
        'import src.infrastructure', 
        modified_content
    )
    
    # Check if content was modified
    if content != modified_content:
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(modified_content)
            return True
        except Exception as e:
            print(f"Error writing to {file_path}: {e}")
            return False
    
    return False

def main():
    """Fix import paths in Python files in key directories."""
    # Get the project root directory
    project_root = Path(os.getcwd())
    
    # Key directories to focus on
    key_dirs = [
        'src/core',
        'src/infrastructure',
        'src/services',
        'src/validation'
    ]
    
    # Find Python files in key directories
    python_files = []
    for key_dir in key_dirs:
        dir_path = project_root / key_dir
        if dir_path.exists():
            python_files.extend(dir_path.glob('**/*.py'))
    
    # Count of modified files
    modified_count = 0
    error_count = 0
    
    print(f"Scanning {len(python_files)} Python files in key directories...")
    
    # Fix imports in each file
    for file_path in python_files:
        try:
            if fix_imports(file_path):
                print(f"Fixed imports in {file_path}")
                modified_count += 1
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            error_count += 1
    
    print(f"Fixed imports in {modified_count} files.")
    if error_count > 0:
        print(f"Encountered errors in {error_count} files.")

if __name__ == "__main__":
    main()
