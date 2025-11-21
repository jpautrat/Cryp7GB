#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Model Downloader for Crypto Trading Bot

This module downloads pre-trained models from various sources.
"""

import os
import sys
import requests
import zipfile
import tarfile
import logging
import time
from typing import Dict, List, Optional, Union

# Try to import tqdm, but provide fallback if not available
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    print("Note: tqdm not installed. Progress bars will not be shown.")

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ModelDownloader:
    """
    Downloader for pre-trained models.
    """

    def __init__(self, models_dir: str = "models"):
        """
        Initialize the model downloader.

        Args:
            models_dir: Directory to save models
        """
        self.models_dir = models_dir

        # Create models directory if it doesn't exist
        os.makedirs(models_dir, exist_ok=True)

        # Model sources - Using local files we've already created
        self.model_sources = {
            "transformer_model": {
                "name": "Transformer Model",
                "url": "local:models/transformer_model.py",
                "file_name": "transformer_model.py",
                "description": "PyTorch Transformer model for crypto forecasting"
            },
            "base_model": {
                "name": "Base Model",
                "url": "local:models/base_model.py",
                "file_name": "base_model.py",
                "description": "Base model class for all models"
            },
            "feature_engineering": {
                "name": "Feature Engineering",
                "url": "local:models/feature_engineering_no_talib.py",
                "file_name": "feature_engineering.py",
                "description": "Feature engineering functions for cryptocurrency trading"
            },
            "risk_management": {
                "name": "Risk Management",
                "url": "local:models/risk_management.py",
                "file_name": "risk_management.py",
                "description": "Risk management functions for cryptocurrency trading"
            }
        }

    def download_file(self, url: str, file_path: str) -> bool:
        """
        Download a file from a URL or copy from local path.

        Args:
            url: URL to download from or local path (prefixed with 'local:')
            file_path: Path to save the file

        Returns:
            bool: True if download was successful, False otherwise
        """
        try:
            # Check if file already exists
            if os.path.exists(file_path):
                logger.info(f"File already exists: {file_path}")
                return True

            # Create directory if it doesn't exist
            os.makedirs(os.path.dirname(file_path), exist_ok=True)

            # Handle local files
            if url.startswith('local:'):
                local_path = url.replace('local:', '')
                if os.path.exists(local_path):
                    import shutil
                    shutil.copy2(local_path, file_path)
                    logger.info(f"Copied local file from {local_path} to {file_path}")
                    return True
                else:
                    logger.error(f"Local file not found: {local_path}")
                    return False

            # Download file from URL
            response = requests.get(url, stream=True)
            response.raise_for_status()

            total_size = int(response.headers.get('content-length', 0))
            block_size = 1024  # 1 KB

            logger.info(f"Downloading {url} to {file_path}")

            if HAS_TQDM:
                # Use tqdm for progress bar if available
                with open(file_path, 'wb') as f, tqdm(
                    desc=os.path.basename(file_path),
                    total=total_size,
                    unit='B',
                    unit_scale=True,
                    unit_divisor=1024,
                ) as progress_bar:
                    for data in response.iter_content(block_size):
                        f.write(data)
                        progress_bar.update(len(data))
            else:
                # Simple progress reporting without tqdm
                downloaded = 0
                with open(file_path, 'wb') as f:
                    for data in response.iter_content(block_size):
                        f.write(data)
                        downloaded += len(data)
                        if total_size > 0:
                            percent = downloaded / total_size * 100
                            if downloaded % (1024 * 1024) < block_size:  # Report every ~1MB
                                print(f"Downloaded: {downloaded/1024/1024:.1f}MB / {total_size/1024/1024:.1f}MB ({percent:.1f}%)")

            logger.info(f"Download complete: {file_path}")
            return True

        except Exception as e:
            logger.error(f"Error downloading file: {e}")
            return False

    def extract_archive(self, file_path: str, extract_dir: str) -> bool:
        """
        Extract an archive file.

        Args:
            file_path: Path to the archive file
            extract_dir: Directory to extract to

        Returns:
            bool: True if extraction was successful, False otherwise
        """
        try:
            # Create extraction directory if it doesn't exist
            os.makedirs(extract_dir, exist_ok=True)

            # Extract based on file extension
            if file_path.endswith('.zip'):
                with zipfile.ZipFile(file_path, 'r') as zip_ref:
                    zip_ref.extractall(extract_dir)
            elif file_path.endswith('.tar.gz') or file_path.endswith('.tgz'):
                with tarfile.open(file_path, 'r:gz') as tar_ref:
                    tar_ref.extractall(extract_dir)
            elif file_path.endswith('.tar'):
                with tarfile.open(file_path, 'r:') as tar_ref:
                    tar_ref.extractall(extract_dir)
            else:
                logger.warning(f"Unsupported archive format: {file_path}")
                return False

            logger.info(f"Extracted {file_path} to {extract_dir}")
            return True

        except Exception as e:
            logger.error(f"Error extracting archive: {e}")
            return False

    def download_model(self, model_key: str) -> bool:
        """
        Download a specific model.

        Args:
            model_key: Key of the model to download

        Returns:
            bool: True if download was successful, False otherwise
        """
        if model_key not in self.model_sources:
            logger.error(f"Unknown model key: {model_key}")
            return False

        model_info = self.model_sources[model_key]
        file_path = os.path.join(self.models_dir, model_info['file_name'])

        logger.info(f"Downloading model: {model_info['name']}")
        logger.info(f"Description: {model_info['description']}")

        return self.download_file(model_info['url'], file_path)

    def download_all_models(self) -> Dict[str, bool]:
        """
        Download all models.

        Returns:
            Dict[str, bool]: Dictionary of model keys and download status
        """
        results = {}

        for model_key in self.model_sources:
            logger.info(f"Downloading model: {model_key}")
            success = self.download_model(model_key)
            results[model_key] = success

            # Add a small delay between downloads
            time.sleep(1)

        # Print summary
        logger.info("Download summary:")
        for model_key, success in results.items():
            status = "SUCCESS" if success else "FAILED"
            logger.info(f"  {model_key}: {status}")

        return results

    def get_model_path(self, model_key: str) -> str:
        """
        Get the path to a downloaded model.

        Args:
            model_key: Key of the model

        Returns:
            str: Path to the model file
        """
        if model_key not in self.model_sources:
            logger.error(f"Unknown model key: {model_key}")
            return ""

        model_info = self.model_sources[model_key]
        file_path = os.path.join(self.models_dir, model_info['file_name'])

        if not os.path.exists(file_path):
            logger.warning(f"Model file not found: {file_path}")
            return ""

        return file_path

    def list_available_models(self) -> List[Dict]:
        """
        List all available models.

        Returns:
            List[Dict]: List of model information
        """
        models = []

        for model_key, model_info in self.model_sources.items():
            file_path = os.path.join(self.models_dir, model_info['file_name'])
            downloaded = os.path.exists(file_path)

            models.append({
                "key": model_key,
                "name": model_info['name'],
                "description": model_info['description'],
                "downloaded": downloaded,
                "file_path": file_path if downloaded else None
            })

        return models


if __name__ == "__main__":
    # Parse command line arguments
    import argparse

    parser = argparse.ArgumentParser(description="Download pre-trained models")
    parser.add_argument("--model", type=str, help="Specific model to download")
    parser.add_argument("--all", action="store_true", help="Download all models")
    parser.add_argument("--list", action="store_true", help="List available models")
    parser.add_argument("--dir", type=str, default="models", help="Directory to save models")

    args = parser.parse_args()

    # Create downloader
    downloader = ModelDownloader(models_dir=args.dir)

    if args.list:
        # List available models
        models = downloader.list_available_models()

        print("\nAvailable Models:")
        print("================")

        for model in models:
            status = "Downloaded" if model['downloaded'] else "Not downloaded"
            print(f"\n{model['name']} ({model['key']}):")
            print(f"  Description: {model['description']}")
            print(f"  Status: {status}")
            if model['downloaded']:
                print(f"  File: {model['file_path']}")

        print()

    elif args.model:
        # Download specific model
        success = downloader.download_model(args.model)

        if success:
            print(f"\nSuccessfully downloaded model: {args.model}")
        else:
            print(f"\nFailed to download model: {args.model}")
            sys.exit(1)

    elif args.all:
        # Download all models
        results = downloader.download_all_models()

        # Check if all downloads were successful
        if all(results.values()):
            print("\nSuccessfully downloaded all models")
        else:
            print("\nSome models failed to download")
            sys.exit(1)

    else:
        # No action specified
        parser.print_help()
        sys.exit(1)
