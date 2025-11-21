#!/usr/bin/env python
"""
Event Loop Patch for Windows

This module patches the event loop policy on Windows to use the SelectorEventLoop.
This is required for aiodns to work properly on Windows.
"""

import sys
import asyncio
import logging
import os

logger = logging.getLogger(__name__)

def apply_event_loop_patch():
    """
    Apply the event loop patch for Windows.

    This is required for aiodns to work properly on Windows, which is used by ccxt
    for DNS resolution when connecting to exchanges.

    Returns:
        bool: True if patch was applied successfully, False otherwise
    """
    # Only apply on Windows
    if sys.platform != 'win32':
        logger.info("Not on Windows, no need to apply event loop patch")
        return True

    try:
        # Set the event loop policy to use SelectorEventLoop on Windows
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

        # Create a new event loop with the correct policy
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)

        logger.info("Applied Windows event loop patch (WindowsSelectorEventLoopPolicy)")
        logger.info(f"Current event loop: {asyncio.get_event_loop().__class__.__name__}")

        # Set environment variable to indicate patch has been applied
        os.environ["EVENT_LOOP_PATCHED"] = "1"

        return True
    except Exception as e:
        logger.error(f"Error applying Windows event loop patch: {e}")
        return False

def is_patched():
    """
    Check if the event loop patch has been applied.

    Returns:
        bool: True if patch has been applied, False otherwise
    """
    # Only relevant on Windows
    if sys.platform != 'win32':
        # Not needed on non-Windows platforms
        logger.debug("Not on Windows, no need for event loop patch")
        return True

    # Check environment variable first (faster)
    if os.environ.get("EVENT_LOOP_PATCHED") == "1":
        logger.debug("Event loop patch already applied (environment variable)")
        return True

    # Check current event loop policy
    try:
        is_selector_policy = isinstance(asyncio.get_event_loop_policy(), asyncio.WindowsSelectorEventLoopPolicy)
        if is_selector_policy:
            logger.debug("Event loop patch already applied (policy check)")
        return is_selector_policy
    except Exception as e:
        logger.error(f"Error checking event loop policy: {e}")
        return False

def ensure_patched():
    """
    Ensure the event loop patch is applied.

    Returns:
        bool: True if patch is applied (either already or newly), False if failed
    """
    if is_patched():
        logger.info("Event loop already patched")
        return True

    logger.info("Event loop not patched, applying patch now")
    return apply_event_loop_patch()
