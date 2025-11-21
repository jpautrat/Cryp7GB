# Model Service for Institutional Crypto Trading System

This package provides a microservice for managing machine learning models for cryptocurrency trading.

## Overview

The Model Service is responsible for:

1. Managing machine learning models (registration, versioning, storage)
2. Loading models for inference
3. Making predictions with models
4. Training new models
5. Evaluating model performance

## Components

- **ModelService**: Main service class that handles API requests and manages models
- **ModelRegistry**: Registry for storing and retrieving models
- **ModelLoader**: Loader for loading models and making predictions
- **ModelTrainer**: Trainer for training and evaluating models
- **ModelStrategyIntegration**: Integration between ML models and trading strategies
- **ModelEnsemble**: Ensemble methods for combining multiple models
- **ModelMonitoring**: Monitoring for model performance, drift, and other metrics
- **ModelBacktesting**: Backtesting for evaluating models on historical data
- **FeatureEngineering**: Feature generation and selection for machine learning models
- **ModelDeployment**: Model deployment and versioning management
- **ModelServing**: High-performance model serving with caching and batching
- **ModelExplainability**: Explainability methods for understanding model predictions
- **ExplainabilityVisualization**: Visualization of model explanations
- **ModelVersioning**: Version control for models with tagging and comparison
- **ModelLifecycle**: Lifecycle management with governance and approval workflows
- **ModelServiceClient**: Client for interacting with the model service API

## Supported Model Types

The service supports the following types of models:

- **PyTorch**: Deep learning models (LSTM, Transformer, etc.)
- **TensorFlow/Keras**: Deep learning models
- **scikit-learn**: Traditional machine learning models
- **XGBoost**: Gradient boosting models
- **LightGBM**: Gradient boosting models

## Included Models

The service includes the following pre-implemented models:

1. **LSTM Price Predictor**: LSTM model for cryptocurrency price prediction
2. **XGBoost Price Predictor**: XGBoost model for cryptocurrency price prediction
3. **Autoencoder Anomaly Detector**: Autoencoder model for detecting anomalies in market data
4. **BERT Sentiment Analyzer**: BERT model for analyzing sentiment in cryptocurrency news

## API Endpoints

### Model Management

- `GET /models`: List available models
- `GET /models/{model_id}`: Get model details
- `GET /models/{model_id}/download`: Download model file
- `POST /models`: Register a new model
- `POST /models/{model_id}/metrics`: Update model metrics
- `DELETE /models/{model_id}`: Delete a model

### Prediction

- `POST /models/{model_id}/predict`: Make predictions with a model
- `POST /models/ensemble/predict`: Make predictions with an ensemble of models

### Training

- `POST /models/train`: Train a new model
- `GET /models/training/{job_id}`: Get training job status

### Evaluation

- `POST /models/{model_id}/evaluate`: Evaluate a model on a dataset
- `GET /models/evaluation/{job_id}`: Get evaluation job status

### Backtesting

- `POST /models/backtest`: Backtest a model on historical data
- `POST /models/backtest/compare`: Compare multiple models on the same dataset

### Monitoring

- `GET /models/monitoring/alerts`: Get monitoring alerts
- `GET /models/monitoring/logs/{model_id}`: Get prediction logs for a model
- `GET /models/monitoring/metrics/{model_id}`: Get metrics for a model

### Feature Engineering

- `POST /models/features/generate`: Generate features for data
- `POST /models/features/select`: Select features from data
- `POST /models/features/preprocess`: Preprocess data

### Deployment

- `POST /models/deploy`: Deploy a model
- `POST /models/undeploy`: Undeploy a model
- `GET /models/deployments`: List all deployments
- `GET /models/deployments/{model_id}`: Get deployment information
- `POST /models/export`: Export a model to a specific format
- `POST /models/bundle`: Create a model bundle for deployment

### Serving

- `POST /models/serve/predict`: Make predictions with a model using the serving layer
- `POST /models/serve/predict_multiple`: Make multiple predictions in parallel
- `POST /models/serve/batch_processor`: Register a batch processor for a model
- `POST /models/serve/warmup`: Warm up a model by making multiple predictions
- `GET /models/serve/stats`: Get serving statistics

### Explainability

- `POST /models/explain`: Explain a model prediction
- `GET /models/explain/methods/{model_id}`: Get supported explainability methods for a model
- `POST /models/explain/report`: Generate a comprehensive explanation report
- `POST /models/explain/visualize`: Visualize an explanation
- `POST /models/explain/visualize_report`: Visualize a comprehensive explanation report

### Versioning

- `POST /models/versions/create`: Create a new version of a model
- `GET /models/versions/{model_id}`: List versions for a model
- `GET /models/versions/{model_id}/{version_id}`: Get version details
- `POST /models/versions/update`: Update version information
- `POST /models/versions/tag`: Tag a version
- `GET /models/versions/tags/{model_id}`: List tags for a model
- `GET /models/versions/history/{model_id}`: Get version history for a model
- `POST /models/versions/compare`: Compare two versions of a model

### Lifecycle Management

- `GET /models/lifecycle/{model_id}`: Get the current lifecycle stage of a model
- `POST /models/lifecycle/set_stage`: Set the lifecycle stage of a model
- `POST /models/lifecycle/request_approval`: Request approval for a model version to move to a new stage
- `POST /models/lifecycle/approve`: Approve a stage transition request
- `POST /models/lifecycle/reject`: Reject a stage transition request
- `GET /models/lifecycle/approval_requests/{model_id}`: Get approval requests for a model
- `POST /models/lifecycle/add_test_result`: Add test result for a model version
- `GET /models/lifecycle/test_results/{model_id}/{version_id}`: Get test results for a model version
- `GET /models/lifecycle/models_by_stage/{stage}`: Get models by lifecycle stage
- `POST /models/lifecycle/deprecate`: Deprecate a model
- `POST /models/lifecycle/archive`: Archive a model
- `GET /models/lifecycle/governance_rules`: Get governance rules
- `POST /models/lifecycle/update_governance_rules`: Update governance rules for a stage

## Usage

### Starting the Service

```bash
python run_model_service.py
```

### Testing the Service

```bash
python test_model_service.py
```

## Configuration

The service can be configured using the `config.json` file. The following configuration options are available:

```json
{
  "services": {
    "model": {
      "host": "localhost",
      "port": 8506,
      "models_dir": "data/models",
      "batch_size": 64,
      "update_interval_s": 3600,
      "deployment": {
        "deployment_dir": "data/deployments",
        "max_concurrent_models": 10,
        "model_ttl": 3600
      },
      "serving": {
        "cache_ttl": 60,
        "max_cache_size": 10000,
        "batch_size": 32,
        "batch_timeout": 0.1,
        "num_workers": 4
      },
      "explainability": {
        "cache_enabled": true,
        "cache_ttl": 300,
        "max_cache_size": 1000
      },
      "explainability_visualization": {
        "figure_size": [10, 6],
        "dpi": 100,
        "style": "seaborn-darkgrid"
      },
      "versioning": {
        "version_dir": "data/versions",
        "max_versions_per_model": 10,
        "auto_version": true,
        "compare_metrics": ["accuracy", "precision", "recall", "f1"]
      },
      "lifecycle": {
        "lifecycle_dir": "data/lifecycle",
        "require_approval": true,
        "auto_tag_stage": true,
        "governance_rules": {
          "development": {
            "require_approval": false,
            "required_approvers": [],
            "required_tests": ["unit_tests"],
            "auto_transition": false
          },
          "validation": {
            "require_approval": true,
            "required_approvers": ["data_scientist"],
            "required_tests": ["unit_tests", "integration_tests", "validation_tests"],
            "auto_transition": false
          },
          "staging": {
            "require_approval": true,
            "required_approvers": ["data_scientist", "risk_manager"],
            "required_tests": ["unit_tests", "integration_tests", "validation_tests", "performance_tests"],
            "auto_transition": false
          },
          "production": {
            "require_approval": true,
            "required_approvers": ["data_scientist", "risk_manager", "head_trader"],
            "required_tests": ["unit_tests", "integration_tests", "validation_tests", "performance_tests", "stress_tests"],
            "auto_transition": false
          }
        }
      }
    }
  },
  "models": {
    "lstm_price_predictor": {
      "input_size": 10,
      "hidden_size": 64,
      "num_layers": 2,
      "output_size": 1,
      "dropout": 0.2,
      "sequence_length": 20
    },
    "xgboost_price_predictor": {
      "n_estimators": 100,
      "max_depth": 6,
      "learning_rate": 0.1,
      "subsample": 0.8,
      "colsample_bytree": 0.8
    },
    "autoencoder_anomaly_detector": {
      "input_size": 10,
      "hidden_sizes": [64, 32],
      "latent_size": 8,
      "dropout": 0.2
    },
    "bert_sentiment_analyzer": {
      "pretrained_model_name": "bert-base-uncased",
      "num_classes": 3
    }
  }
}
```

## Usage Examples

### Model Versioning

```python
# Create a new version of a model
version_info = await model_versioning.create_version(
    model_id="model-123",
    version_name="v1.2.0",
    description="Improved feature selection",
    tags=["production-candidate", "feature-selection"],
    metadata={
        "accuracy": 0.92,
        "precision": 0.89,
        "recall": 0.94,
        "f1": 0.91
    }
)

# List versions for a model
versions = await model_versioning.list_versions(
    model_id="model-123",
    limit=10,
    offset=0,
    sort_by="created_at",
    sort_order="desc"
)

# Compare two versions
comparison = await model_versioning.compare_versions(
    model_id="model-123",
    version_id_1="version-abc",
    version_id_2="version-xyz",
    metrics=["accuracy", "precision", "recall", "f1"]
)
```

### Model Lifecycle Management

```python
# Set the lifecycle stage of a model
stage_change = await model_lifecycle.set_model_stage(
    model_id="model-123",
    stage="validation",
    version_id="version-abc",
    user_id="user-456",
    comment="Moving to validation for testing"
)

# Request approval for a model version to move to a new stage
approval_request = await model_lifecycle.request_approval(
    model_id="model-123",
    version_id="version-abc",
    target_stage="staging",
    user_id="user-456",
    comment="Ready for staging environment"
)

# Approve a stage transition request
approval_request = await model_lifecycle.approve_request(
    model_id="model-123",
    request_id="req-789",
    approver_id="user-789",
    approver_role="data_scientist",
    comment="Approved after validation tests"
)

# Add test result for a model version
test_result = await model_lifecycle.add_test_result(
    model_id="model-123",
    version_id="version-abc",
    test_name="validation_tests",
    test_result="pass",
    metrics={
        "accuracy": 0.92,
        "precision": 0.89,
        "recall": 0.94,
        "f1": 0.91
    },
    user_id="user-456"
)
```

## Dependencies

- Python 3.8+
- PyTorch
- TensorFlow (optional)
- scikit-learn (optional)
- XGBoost (optional)
- LightGBM (optional)
- Transformers (optional, for BERT)
- FastAPI
- aiohttp
- numpy
- pandas
