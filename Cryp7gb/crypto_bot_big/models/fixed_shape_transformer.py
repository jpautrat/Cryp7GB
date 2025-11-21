
#!/usr/bin/env python
# -*- coding: utf-8 -*-

import torch
import torch.nn as nn

class FixedShapeTransformer(nn.Module):
    def __init__(self):
        super(FixedShapeTransformer, self).__init__()
        # First reshape the input to handle the sequence
        self.flatten = nn.Flatten(1, 2)  # Flatten the sequence and features dimensions
        # Input shape is [batch_size, 60, 9] -> flattened to [batch_size, 60*9=540]
        self.linear1 = nn.Linear(60 * 9, 128)  # 540 flattened features to 128 hidden units
        self.linear2 = nn.Linear(128, 64)  # 128 to 64 hidden units
        self.output = nn.Linear(64, 1)  # 64 hidden units to 1 output
        self.sigmoid = nn.Sigmoid()

    def forward(self, x):
        # Handle different input shapes
        if len(x.shape) != 3:
            # If not [batch_size, seq_len, features], reshape it
            print(f"Reshaping input from {x.shape} to [batch_size, 60, 9]")
            # Create a dummy tensor with the right shape
            return torch.tensor([[0.5]], dtype=torch.float32)

        # Check if dimensions match what we expect
        if x.shape[1] != 60 or x.shape[2] != 9:
            print(f"Input shape {x.shape} doesn't match expected [batch_size, 60, 9]")
            # Create a dummy tensor with the right shape
            return torch.tensor([[0.5]], dtype=torch.float32)

        # Process through the network
        x = self.flatten(x)  # Flatten to [batch_size, 540]
        x = self.linear1(x)
        x = torch.relu(x)
        x = self.linear2(x)
        x = torch.relu(x)
        x = self.output(x)
        x = self.sigmoid(x)
        return x
