# Machine Learning Models for Cryptocurrency Trading

This directory contains the machine learning models used for cryptocurrency price prediction in the trading system.

## Model Types

The system uses multiple model types for ensemble prediction:

1. **Transformer Model**: A TimeSeriesTransformer architecture for sequence-to-sequence prediction.
2. **LSTM Model**: A Long Short-Term Memory network for time series prediction.
3. **Random Forest Model**: A tree-based ensemble model for regression.
4. **XGBoost Model**: A gradient boosting model for regression (optional, requires XGBoost installation).

## Model Management

The `model_manager.py` file provides a unified interface for loading, managing, and making predictions with multiple models. Key features include:

- Loading models of different types (PyTorch, scikit-learn, Keras)
- Ensemble prediction with weighted model outputs
- Model performance tracking and dynamic weight adjustment
- GPU acceleration for PyTorch models

## Pre-trained Models

Pre-trained models are stored in the `pretrained` directory. The system includes scripts to create pre-trained models:

- `create_pretrained_model.py`: Creates a pre-trained transformer model
- `create_pretrained_lstm.py`: Creates a pre-trained LSTM model
- `create_pretrained_rf.py`: Creates a pre-trained Random Forest model
- `create_pretrained_xgb.py`: Creates a pre-trained XGBoost model (requires XGBoost installation)
- `create_all_models.py`: Creates all pre-trained models and updates the main configuration

## Model Performance Tracking

The system tracks model performance over time and adjusts model weights based on recent accuracy. This ensures that the best-performing models have more influence on the final prediction.

## Usage

To use the models in the trading system:

1. Initialize the model manager:
   ```python
   from models.model_manager import ModelManager
   model_manager = ModelManager(config_path="config.json", use_gpu=True)
   ```

2. Prepare features for prediction:
   ```python
   features = {
       "pytorch": sequence_data,  # Shape: [batch_size, seq_len, features]
       "sklearn": tabular_data    # Shape: [batch_size, features]
   }
   ```

3. Make predictions:
   ```python
   prediction = model_manager.predict(features)
   signal = prediction["signal"]  # 1 for buy, 0 for no action
   confidence = prediction["confidence"]
   ```

4. Update model performance:
   ```python
   # After observing the actual outcome
   model_manager.update_model_performance("transformer", correct=True)
   model_manager.update_model_performance("lstm", correct=False)
   
   # Update weights based on performance
   model_manager.update_model_weights()
   ```

## Model Configuration

Models are configured in the main `config.json` file with the following structure:

```json
{
  "models": {
    "transformer": {
      "enabled": true,
      "path": "models/pretrained/transformer_model.pth",
      "type": "pytorch",
      "weight": 0.4
    },
    "lstm": {
      "enabled": true,
      "path": "models/pretrained/lstm_model.pth",
      "type": "pytorch",
      "weight": 0.3
    },
    "random_forest": {
      "enabled": true,
      "path": "models/pretrained/rf_model.pkl",
      "type": "sklearn",
      "weight": 0.15
    },
    "xgboost": {
      "enabled": true,
      "path": "models/pretrained/xgb_model.pkl",
      "type": "sklearn",
      "weight": 0.15
    }
  },
  "model_selection": {
    "method": "ensemble",
    "update_interval": 3600,
    "performance_window": 24
  }
}
```

## Input Data

All models expect the following input features:

- Sequence length: 60 time steps
- Features: 9 technical indicators
- For PyTorch models: Shape [batch_size, seq_len, features]
- For scikit-learn models: Shape [batch_size, features]
