#!/usr/bin/env python
"""
Fix Import Paths for Institutional Crypto Trading System

This script fixes import paths in Python files to use the correct package structure.
It replaces 'from src.infrastructure' with 'from src.infrastructure' in all Python files.
"""

import os
import re
import sys
from pathlib import Path

def fix_imports(file_path):
    """Fix import paths in a Python file."""
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
    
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
        with open(file_path, 'w', encoding='utf-8') as f:
            f.write(modified_content)
        return True
    
    return False

def main():
    """Fix import paths in all Python files."""
    # Get the project root directory
    project_root = Path(os.getcwd())
    
    # Find all Python files
    python_files = list(project_root.glob('**/*.py'))
    
    # Count of modified files
    modified_count = 0
    
    print(f"Scanning {len(python_files)} Python files for incorrect import paths...")
    
    # Fix imports in each file
    for file_path in python_files:
        if fix_imports(file_path):
            print(f"Fixed imports in {file_path}")
            modified_count += 1
    
    print(f"Fixed imports in {modified_count} files.")

if __name__ == "__main__":
    main()
