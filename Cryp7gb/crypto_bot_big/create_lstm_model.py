import torch
import torch.nn as nn

class LSTMPricePredictor(nn.Module):
    def __init__(self, input_size=9, hidden_size=64, num_layers=2, output_size=1, dropout=0.2):
        super(LSTMPricePredictor, self).__init__()
        self.input_size = input_size
        self.hidden_size = hidden_size
        self.num_layers = num_layers
        self.output_size = output_size
        self.dropout = dropout
        self.lstm = nn.LSTM(input_size=input_size, hidden_size=hidden_size, num_layers=num_layers, batch_first=True, dropout=dropout if num_layers > 1 else 0)
        self.fc1 = nn.Linear(hidden_size, hidden_size // 2)
        self.relu = nn.ReLU()
        self.dropout_layer = nn.Dropout(dropout)
        self.fc2 = nn.Linear(hidden_size // 2, output_size)
    
    def forward(self, x):
        lstm_out, _ = self.lstm(x)
        lstm_out = lstm_out[:, -1, :]
        out = self.fc1(lstm_out)
        out = self.relu(out)
        out = self.dropout_layer(out)
        out = self.fc2(out)
        return out

model = LSTMPricePredictor()
torch.save(model, 'models/pretrained/lstm_model.pth')
print('LSTM model saved')

# Create transformer model
class TimeSeriesTransformer(nn.Module):
    def __init__(self, input_dim=9, d_model=64, nhead=4, num_encoder_layers=2, dim_feedforward=128, dropout=0.1, output_dim=1):
        super(TimeSeriesTransformer, self).__init__()
        self.input_embedding = nn.Linear(input_dim, d_model)
        encoder_layers = nn.TransformerEncoderLayer(d_model=d_model, nhead=nhead, dim_feedforward=dim_feedforward, dropout=dropout, batch_first=True)
        self.transformer_encoder = nn.TransformerEncoder(encoder_layer=encoder_layers, num_layers=num_encoder_layers)
        self.output_layer = nn.Linear(d_model, output_dim)
        
    def forward(self, src, src_mask=None):
        src = self.input_embedding(src)
        output = self.transformer_encoder(src, src_mask)
        output = output[:, -1, :]
        output = self.output_layer(output)
        return output

transformer_model = TimeSeriesTransformer()
torch.save(transformer_model, 'models/pretrained/transformer_model.pth')
print('Transformer model saved')

# Create random forest model
import pickle
from sklearn.ensemble import RandomForestRegressor

rf_model = RandomForestRegressor(n_estimators=100, max_depth=10, random_state=42)
with open('models/pretrained/rf_model.pkl', 'wb') as f:
    pickle.dump(rf_model, f)
print('Random Forest model saved')

# Create XGBoost model
try:
    import xgboost as xgb
    xgb_model = xgb.XGBRegressor(n_estimators=100, max_depth=6, learning_rate=0.1, random_state=42)
    with open('models/pretrained/xgb_model.pkl', 'wb') as f:
        pickle.dump(xgb_model, f)
    print('XGBoost model saved')
except ImportError:
    print('XGBoost not installed, skipping XGBoost model')
