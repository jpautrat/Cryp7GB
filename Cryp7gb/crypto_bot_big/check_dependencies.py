#!/usr/bin/env python
"""
Dependency Checker for Institutional Crypto Trading System

This script checks if all required dependencies are installed and reports any missing packages.
"""

import importlib
import sys
import subprocess
import pkg_resources

# List of required packages
REQUIRED_PACKAGES = [
    "aiokafka",
    "aiohttp",
    "fastapi",
    "uvicorn",
    "torch",
    "scikit-learn",
    "pandas",
    "numpy",
    "python-dotenv",
    "msgpack",
    "pyyaml",
    "psutil",
    "sqlalchemy",
    "asyncpg",
    "influxdb-client",
    "websockets"
]

def check_package(package_name):
    """Check if a package is installed."""
    try:
        importlib.import_module(package_name)
        return True
    except ImportError:
        return False

def get_package_version(package_name):
    """Get the version of an installed package."""
    try:
        return pkg_resources.get_distribution(package_name).version
    except pkg_resources.DistributionNotFound:
        return None

def main():
    """Check all dependencies."""
    print("=" * 60)
    print("DEPENDENCY CHECKER FOR INSTITUTIONAL CRYPTO TRADING SYSTEM")
    print("=" * 60)
    print()

    # Check Python version
    python_version = sys.version.split()[0]
    print(f"Python version: {python_version}")
    if tuple(map(int, python_version.split('.'))) < (3, 8):
        print("WARNING: Python 3.8 or higher is recommended")
    print()

    # Check CUDA availability
    try:
        import torch
        cuda_available = torch.cuda.is_available()
        cuda_version = torch.version.cuda if cuda_available else "Not available"
        device_count = torch.cuda.device_count() if cuda_available else 0
        device_name = torch.cuda.get_device_name(0) if cuda_available and device_count > 0 else "N/A"
        
        print(f"CUDA available: {cuda_available}")
        print(f"CUDA version: {cuda_version}")
        print(f"GPU devices: {device_count}")
        print(f"GPU name: {device_name}")
    except ImportError:
        print("PyTorch not installed, cannot check CUDA availability")
    print()

    # Check required packages
    print("Checking required packages:")
    print("-" * 60)
    print(f"{'Package':<20} {'Status':<10} {'Version':<15}")
    print("-" * 60)
    
    missing_packages = []
    for package in REQUIRED_PACKAGES:
        installed = check_package(package)
        version = get_package_version(package) if installed else "N/A"
        status = "Installed" if installed else "Missing"
        
        print(f"{package:<20} {status:<10} {version:<15}")
        
        if not installed:
            missing_packages.append(package)
    
    print()
    
    # Report missing packages
    if missing_packages:
        print("Missing packages:")
        for package in missing_packages:
            print(f"  - {package}")
        print()
        print("To install missing packages, run:")
        print(f"pip install {' '.join(missing_packages)}")
    else:
        print("All required packages are installed!")
    
    print()
    print("=" * 60)

if __name__ == "__main__":
    main()
