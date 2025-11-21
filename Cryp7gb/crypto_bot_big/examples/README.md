# Model Service Examples

This directory contains example scripts demonstrating how to use the model service components of the institutional crypto trading system.

## Overview

The model service is a microservice for managing machine learning models for cryptocurrency trading. It provides functionality for:

1. Model registration and storage
2. Model versioning and lifecycle management
3. Model prediction and inference
4. Model training and evaluation
5. Model explainability and visualization

## Examples

### Basic Examples

- **explainability_example.py**: Demonstrates how to use the model explainability components to explain model predictions.

### Versioning and Lifecycle Management

- **versioning_lifecycle_example.py**: Demonstrates how to use the model versioning and lifecycle management components directly.
- **client_versioning_lifecycle.py**: Demonstrates how to use the model service client to interact with the versioning and lifecycle management components.

### Integration Examples

- **model_service_integration.py**: Comprehensive example demonstrating the integration of all model service components, including model registration, versioning, lifecycle management, prediction, and explainability.

## Running the Examples

### Prerequisites

1. Make sure you have installed all the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Start the model service:
   ```bash
   python src/run_model_service.py
   ```

### Running an Example

To run an example, use the following command:

```bash
python examples/example_name.py
```

For example, to run the versioning and lifecycle management example:

```bash
python examples/versioning_lifecycle_example.py
```

## Example Workflows

### Model Versioning Workflow

1. Register a model with the model registry
2. Create multiple versions of the model with different configurations
3. Tag versions for specific purposes (e.g., "production", "staging")
4. Compare versions to evaluate improvements

### Model Lifecycle Management Workflow

1. Set the initial stage of a model version to "development"
2. Add test results for the model version
3. Request approval to move the model version to "validation"
4. Approve the request to transition the model version
5. Continue through the lifecycle stages (validation, staging, production)
6. Eventually deprecate and archive the model when it's no longer needed

### Full Integration Workflow

1. Register a model with the model service
2. Create multiple versions of the model
3. Manage the lifecycle of the model versions
4. Make predictions with the production model
5. Explain the model's predictions

## API Client Usage

The model service client provides a convenient way to interact with the model service API. Here's a simple example:

```python
import asyncio
from src.services.model.model_service_client import ModelServiceClient

async def main():
    # Create client
    client = ModelServiceClient(host="localhost", port=8506)
    
    # Connect to model service
    await client.connect()
    
    try:
        # List available models
        models = await client.list_models()
        print(f"Found {len(models)} models")
        
        # Get model details
        if models:
            model_id = models[0]["model_id"]
            model_info = await client.get_model(model_id)
            print(f"Model details: {model_info}")
            
            # List versions
            versions = await client.list_versions(model_id)
            print(f"Model has {len(versions)} versions")
            
            # Get model stage
            if versions:
                version_id = versions[0]["version_id"]
                stage = await client.get_model_stage(model_id, version_id)
                print(f"Model stage: {stage}")
    finally:
        # Close client
        await client.close()

if __name__ == "__main__":
    asyncio.run(main())
```

## Additional Resources

For more information about the model service, see the [Model Service README](../src/services/model/README.md).
