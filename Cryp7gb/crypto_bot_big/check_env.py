import sys
import os
import subprocess

def check_environment():
    """Check the Python environment and installed packages."""
    print("Python Environment Information:")
    print(f"Python Executable: {sys.executable}")
    print(f"Python Version: {sys.version}")
    print(f"Python Path: {sys.path}")
    
    print("\nInstalled Packages:")
    try:
        # Use the same Python interpreter to run pip list
        pip_executable = os.path.join(os.path.dirname(sys.executable), "pip")
        result = subprocess.run([pip_executable, "list"], capture_output=True, text=True)
        print(result.stdout)
    except Exception as e:
        print(f"Error running pip list: {e}")
    
    print("\nChecking for specific packages:")
    packages_to_check = [
        "aiokafka",
        "aiohttp",
        "fastapi",
        "uvicorn",
        "numpy",
        "pandas",
        "torch",
        "scikit-learn"
    ]
    
    for package in packages_to_check:
        try:
            __import__(package)
            print(f"✓ {package} is installed")
        except ImportError:
            print(f"✗ {package} is NOT installed")

if __name__ == "__main__":
    check_environment()
