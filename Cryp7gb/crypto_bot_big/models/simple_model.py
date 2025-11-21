#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Simple Model for Crypto Trading Bot

This module implements a simple model that can handle any input shape.
"""

import torch
import torch.nn as nn

class SimpleModel(nn.Module):
    def __init__(self):
        super(SimpleModel, self).__init__()
        self.linear = nn.Linear(9, 1)
        self.sigmoid = nn.Sigmoid()
    
    def forward(self, x):
        # Handle any input shape
        if len(x.shape) == 3:  # [batch_size, seq_len, features]
            # Take the last sequence element
            x = x[:, -1, :]
        elif len(x.shape) == 2 and x.shape[0] == 0:  # Empty batch
            # Return a dummy prediction
            return torch.tensor([[0.5]], dtype=torch.float32)
        
        # Process through the network
        x = self.linear(x)
        x = self.sigmoid(x)
        return x
