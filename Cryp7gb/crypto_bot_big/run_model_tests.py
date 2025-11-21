"""
Run Model Tests

This script runs all the tests for the model service.
"""

import asyncio
import logging
import os
import sys
import unittest

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)

async def run_tests():
    """Run all tests."""
    logger.info("Running model service tests...")
    
    # Run model component tests
    logger.info("Running model component tests...")
    os.system("python tests/test_model_components.py")
    
    # Run model service tests
    logger.info("Running model service tests...")
    os.system("python test_model_service.py")
    
    logger.info("All tests completed")

if __name__ == '__main__':
    asyncio.run(run_tests())
