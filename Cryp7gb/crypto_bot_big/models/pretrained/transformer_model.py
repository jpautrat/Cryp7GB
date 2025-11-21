import torch
import torch.nn as nn
import math

class PositionalEncoding(nn.Module):
    """
    Positional encoding for the Transformer model.
    """
    
    def __init__(self, d_model, max_len=5000):
        """
        Initialize the positional encoding.
        
        Args:
            d_model: Embedding dimension
            max_len: Maximum sequence length
        """
        super(PositionalEncoding, self).__init__()
        
        # Create positional encoding
        pe = torch.zeros(max_len, d_model)
        position = torch.arange(0, max_len, dtype=torch.float).unsqueeze(1)
        div_term = torch.exp(torch.arange(0, d_model, 2).float() * (-math.log(10000.0) / d_model))
        
        pe[:, 0::2] = torch.sin(position * div_term)
        pe[:, 1::2] = torch.cos(position * div_term)
        pe = pe.unsqueeze(0).transpose(0, 1)
        
        # Register buffer (not a parameter, but should be saved and restored)
        self.register_buffer('pe', pe)
        
    def forward(self, x):
        """
        Forward pass.
        
        Args:
            x: Input tensor of shape (sequence_length, batch_size, d_model)
            
        Returns:
            Output tensor of shape (sequence_length, batch_size, d_model)
        """
        return x + self.pe[:x.size(0), :]

class TimeSeriesTransformer(nn.Module):
    """
    Transformer model for time series prediction.
    """
    
    def __init__(self, input_dim=9, d_model=64, nhead=4, num_encoder_layers=2, 
                 num_decoder_layers=2, dim_feedforward=128, dropout=0.1, 
                 output_dim=1, max_seq_len=100):
        """
        Initialize the Transformer model.
        
        Args:
            input_dim: Number of input features
            d_model: Embedding dimension
            nhead: Number of attention heads
            num_encoder_layers: Number of encoder layers
            num_decoder_layers: Number of decoder layers
            dim_feedforward: Dimension of feedforward network
            dropout: Dropout rate
            output_dim: Number of output features
            max_seq_len: Maximum sequence length
        """
        super(TimeSeriesTransformer, self).__init__()
        
        self.input_dim = input_dim
        self.d_model = d_model
        self.nhead = nhead
        self.max_seq_len = max_seq_len
        
        # Input embedding
        self.input_embedding = nn.Linear(input_dim, d_model)
        
        # Positional encoding
        self.positional_encoding = PositionalEncoding(d_model)
        
        # Transformer encoder
        encoder_layers = nn.TransformerEncoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            batch_first=True
        )
        self.transformer_encoder = nn.TransformerEncoder(
            encoder_layer=encoder_layers,
            num_layers=num_encoder_layers
        )
        
        # Output layer
        self.output_layer = nn.Linear(d_model, output_dim)
        
    def forward(self, src, src_mask=None):
        """
        Forward pass.
        
        Args:
            src: Input tensor of shape (batch_size, sequence_length, input_dim)
            src_mask: Source mask
            
        Returns:
            Output tensor of shape (batch_size, output_dim)
        """
        # Input embedding
        src = self.input_embedding(src)  # (batch_size, sequence_length, d_model)
        
        # Transformer encoder
        output = self.transformer_encoder(src, src_mask)  # (batch_size, sequence_length, d_model)
        
        # Take the output from the last time step
        output = output[:, -1, :]  # (batch_size, d_model)
        
        # Output layer
        output = self.output_layer(output)  # (batch_size, output_dim)
        
        return output

# Create and save a pre-trained model
if __name__ == "__main__":
    # Create model
    model = TimeSeriesTransformer(
        input_dim=9,
        d_model=64,
        nhead=4,
        num_encoder_layers=2,
        num_decoder_layers=2,
        dim_feedforward=128,
        dropout=0.1,
        output_dim=1,
        max_seq_len=100
    )
    
    # Save the model
    torch.save(model, "transformer_model.pth")
    print("Model saved to transformer_model.pth")
