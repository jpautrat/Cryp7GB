#!/usr/bin/env python
"""
Comprehensive Import Path Fixer for Institutional Crypto Trading System

This script fixes all types of import paths in Python files to use the correct package structure.
It handles:
1. 'from infrastructure' -> 'from src.infrastructure'
2. 'from services' -> 'from src.services'
3. 'import infrastructure' -> 'import src.infrastructure'
4. 'import services' -> 'import src.services'
5. 'from core' -> 'from src.core'
6. 'import core' -> 'import src.core'
7. 'from data' -> 'from src.data'
8. 'import data' -> 'import src.data'
9. 'from validation' -> 'from src.validation'
10. 'import validation' -> 'import src.validation'

This comprehensive version handles encoding errors, focuses on key directories,
and provides detailed reporting.
"""

import os
import re
import sys
from pathlib import Path
import time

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
            return False, []
    
    # Original content for comparison
    original_content = content
    changes = []
    
    # Define patterns and replacements
    patterns_and_replacements = [
        (r'from\s+infrastructure\b', 'from src.infrastructure'),
        (r'import\s+infrastructure\b', 'import src.infrastructure'),
        (r'from\s+services\b', 'from src.services'),
        (r'import\s+services\b', 'import src.services'),
        (r'from\s+core\b', 'from src.core'),
        (r'import\s+core\b', 'import src.core'),
        (r'from\s+data\b', 'from src.data'),
        (r'import\s+data\b', 'import src.data'),
        (r'from\s+validation\b', 'from src.validation'),
        (r'import\s+validation\b', 'import src.validation'),
    ]
    
    # Apply all patterns
    for pattern, replacement in patterns_and_replacements:
        # Find all matches
        matches = re.finditer(pattern, content)
        for match in matches:
            # Record the change
            changes.append((match.group(0), replacement))
        
        # Apply the replacement
        content = re.sub(pattern, replacement, content)
    
    # Check if content was modified
    if content != original_content:
        try:
            with open(file_path, 'w', encoding='utf-8') as f:
                f.write(content)
            return True, changes
        except Exception as e:
            print(f"Error writing to {file_path}: {e}")
            return False, []
    
    return False, []

def main():
    """Fix import paths in Python files in key directories."""
    start_time = time.time()
    
    # Get the project root directory
    project_root = Path(os.getcwd())
    
    # Key directories to focus on
    key_dirs = [
        'src/core',
        'src/infrastructure',
        'src/services',
        'src/validation',
        'src/data',
        'src/utils',
        'src'  # Include the root src directory
    ]
    
    # Find Python files in key directories
    python_files = []
    for key_dir in key_dirs:
        dir_path = project_root / key_dir
        if dir_path.exists():
            python_files.extend(dir_path.glob('**/*.py'))
    
    # Remove duplicates
    python_files = list(set(python_files))
    
    # Count of modified files
    modified_count = 0
    error_count = 0
    total_changes = 0
    
    print(f"Scanning {len(python_files)} Python files in key directories...")
    
    # Fix imports in each file
    for file_path in python_files:
        try:
            modified, changes = fix_imports(file_path)
            if modified:
                print(f"Fixed imports in {file_path} ({len(changes)} changes)")
                for old, new in changes:
                    print(f"  - {old} -> {new}")
                modified_count += 1
                total_changes += len(changes)
        except Exception as e:
            print(f"Error processing {file_path}: {e}")
            error_count += 1
    
    elapsed_time = time.time() - start_time
    
    print("\nSummary:")
    print(f"- Scanned {len(python_files)} Python files")
    print(f"- Fixed imports in {modified_count} files")
    print(f"- Made {total_changes} total changes")
    if error_count > 0:
        print(f"- Encountered errors in {error_count} files")
    print(f"- Completed in {elapsed_time:.2f} seconds")

if __name__ == "__main__":
    main()
