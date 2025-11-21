#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Run the cryptocurrency trading dashboard.
"""

import os
import sys
import logging
import subprocess

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def check_dependencies():
    """Check if required dependencies are installed."""
    try:
        import flask
        import flask_socketio
        logger.info("All required dependencies are installed.")
        return True
    except ImportError as e:
        logger.error(f"Missing dependency: {e}")
        logger.info("Installing required dependencies...")
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "flask", "flask-socketio"])
            logger.info("Dependencies installed successfully.")
            return True
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to install dependencies: {e}")
            return False

def run_dashboard():
    """Run the cryptocurrency trading dashboard."""
    logger.info("Starting cryptocurrency trading dashboard...")
    
    # Get the directory of this script
    script_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Path to the dashboard app
    dashboard_app = os.path.join(script_dir, "ui", "app.py")
    
    if not os.path.exists(dashboard_app):
        logger.error(f"Dashboard app not found: {dashboard_app}")
        return False
    
    try:
        # Run the dashboard app
        logger.info(f"Running dashboard app: {dashboard_app}")
        subprocess.check_call([sys.executable, dashboard_app])
        return True
    except subprocess.CalledProcessError as e:
        logger.error(f"Failed to run dashboard app: {e}")
        return False
    except KeyboardInterrupt:
        logger.info("Dashboard stopped by user.")
        return True

if __name__ == "__main__":
    if check_dependencies():
        run_dashboard()
