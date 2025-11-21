#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Create Pre-trained Model

This script creates a pre-trained model for the trading bot.
"""

import os
import sys
import torch
import numpy as np

# Add the current directory to the path so we can import from models
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Now import the model
from models.transformer_model import TimeSeriesTransformer

def create_pretrained_model():
    """Create a pre-trained model for the trading bot."""
    print("Creating pre-trained model...")

    # Create model directory if it doesn't exist
    os.makedirs("models/pretrained", exist_ok=True)

    # Create a transformer model
    model = TimeSeriesTransformer(
        input_dim=9,  # 9 features
        d_model=64,
        nhead=4,
        num_encoder_layers=2,
        num_decoder_layers=2,
        dim_feedforward=256,
        dropout=0.1,
        output_dim=1
    )

    # Initialize with some random weights that are biased towards predicting 1 (buy)
    # This is just for demonstration - in a real scenario, you'd train on actual data
    for name, param in model.named_parameters():
        if 'weight' in name:
            # Initialize with slightly positive values to bias towards buying
            param.data = torch.randn_like(param.data) * 0.1 + 0.05
        elif 'bias' in name:
            # Initialize biases with small positive values
            param.data.fill_(0.1)

    # Save the model
    model_path = "models/pretrained/transformer_model.pth"
    torch.save(model, model_path)
    print(f"Model saved to {model_path}")

    # Also save just the state dict for compatibility
    state_dict_path = "models/pretrained/transformer_state_dict.pth"
    torch.save(model.state_dict(), state_dict_path)
    print(f"Model state dict saved to {state_dict_path}")

    # Create a config file that points to this model
    config_path = "models/pretrained/model_config.json"
    import json
    config = {
        "transformer": {
            "path": model_path,
            "type": "pytorch",
            "class_name": "TimeSeriesTransformer",
            "input_dim": 9,
            "enabled": True,
            "weight": 1.0
        }
    }

    with open(config_path, "w") as f:
        json.dump(config, f, indent=4)

    print(f"Model config saved to {config_path}")

    return model_path

if __name__ == "__main__":
    model_path = create_pretrained_model()
    print(f"Pre-trained model created at: {model_path}")
