#!/usr/bin/env python
"""
Fix Python Path for Institutional Crypto Trading System

This script creates a .pth file in the site-packages directory to add the current directory to the Python path.
"""

import os
import site
import sys

def main():
    """Create a .pth file in the site-packages directory."""
    # Get the current directory
    current_dir = os.getcwd()
    
    # Get the site-packages directory
    site_packages = site.getsitepackages()[0]
    
    # Create the .pth file
    pth_file = os.path.join(site_packages, 'crypto_bot.pth')
    
    # Write the current directory to the .pth file
    with open(pth_file, 'w') as f:
        f.write(current_dir)
    
    print(f"Created {pth_file} with content: {current_dir}")
    
    # Create a .env file with environment variables
    env_file = os.path.join(current_dir, '.env')
    
    # Write environment variables to the .env file
    with open(env_file, 'w') as f:
        f.write("USE_SIMPLE_MESSAGE_BUS=true\n")
        f.write("DEVELOPMENT_MODE=true\n")
        f.write("PYTHONPATH=" + current_dir + "\n")
    
    print(f"Created {env_file} with environment variables")

if __name__ == "__main__":
    main()
