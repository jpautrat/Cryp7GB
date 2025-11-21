"""
Explainability Example for Institutional Crypto Trading System

This script demonstrates how to use the explainability components.
"""

import asyncio
import logging
import os
import sys
import json
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import base64
from io import BytesIO

# Add project root to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.services.model.model_service_client import ModelServiceClient
from src.services.model.model_explainability import ModelExplainability
from src.services.model.explainability_visualization import ExplainabilityVisualization
from src.services.model.model_registry import ModelRegistry
from src.services.model.model_loader import ModelLoader

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

async def load_sample_model():
    """Load a sample model for explainability."""
    # Create a simple model for demonstration
    import torch
    import torch.nn as nn
    
    class SimpleModel(nn.Module):
        def __init__(self, input_size=10, hidden_size=20, output_size=1):
            super(SimpleModel, self).__init__()
            self.layer1 = nn.Linear(input_size, hidden_size)
            self.relu = nn.ReLU()
            self.layer2 = nn.Linear(hidden_size, output_size)
        
        def forward(self, x):
            x = self.layer1(x)
            x = self.relu(x)
            x = self.layer2(x)
            return x
    
    # Create model
    model = SimpleModel()
    
    # Create model registry
    model_registry = ModelRegistry(models_dir="data/models")
    
    # Create model loader
    model_loader = ModelLoader()
    
    # Save model to registry
    model_data = BytesIO()
    torch.save(model.state_dict(), model_data)
    model_data.seek(0)
    
    model_id = await model_registry.register_model(
        model_name="simple_price_predictor",
        model_type="pytorch",
        model_data=model_data.read(),
        description="Simple price predictor for explainability example",
        metadata={
            "input_features": ["feature_1", "feature_2", "feature_3", "feature_4", "feature_5", 
                              "feature_6", "feature_7", "feature_8", "feature_9", "feature_10"],
            "output_features": ["price"],
            "architecture": "simple_mlp"
        }
    )
    
    logger.info(f"Model registered with ID: {model_id}")
    
    return model_id, model_registry, model_loader

def generate_sample_data(num_samples=100):
    """Generate sample data for explainability."""
    # Generate random features
    np.random.seed(42)
    
    features = {}
    for i in range(1, 11):
        features[f"feature_{i}"] = np.random.normal(0, 1, num_samples)
    
    # Create DataFrame
    df = pd.DataFrame(features)
    
    # Create target (linear combination of features with some noise)
    df["price"] = (
        2 * df["feature_1"] - 
        1.5 * df["feature_2"] + 
        0.5 * df["feature_3"] - 
        0.8 * df["feature_4"] + 
        0.1 * df["feature_5"] +
        np.random.normal(0, 0.1, num_samples)
    )
    
    return df

async def demonstrate_feature_importance(model_id, model_registry, model_loader):
    """Demonstrate feature importance explainability."""
    logger.info("Demonstrating feature importance explainability...")
    
    # Create explainability instance
    explainability = ModelExplainability(
        model_registry=model_registry,
        model_loader=model_loader
    )
    
    # Create visualization instance
    visualization = ExplainabilityVisualization()
    
    # Generate sample data
    df = generate_sample_data(num_samples=1)
    
    # Create features dictionary
    features = df.iloc[0].drop("price").to_dict()
    
    # Get explanation
    explanation = await explainability.explain(
        model_id=model_id,
        features=features,
        method="feature_importance"
    )
    
    logger.info(f"Feature importance explanation: {explanation}")
    
    # Visualize explanation
    visualization_img = visualization.visualize_feature_importance(
        explanation=explanation,
        top_n=10,
        title=f"Feature Importance for {model_id}"
    )
    
    # Save visualization
    img_data = base64.b64decode(visualization_img)
    with open("data/feature_importance.png", "wb") as f:
        f.write(img_data)
    
    logger.info("Feature importance visualization saved to data/feature_importance.png")
    
    return explanation

async def demonstrate_shap(model_id, model_registry, model_loader):
    """Demonstrate SHAP explainability."""
    try:
        import shap
        logger.info("Demonstrating SHAP explainability...")
        
        # Create explainability instance
        explainability = ModelExplainability(
            model_registry=model_registry,
            model_loader=model_loader
        )
        
        # Create visualization instance
        visualization = ExplainabilityVisualization()
        
        # Generate sample data
        df = generate_sample_data(num_samples=10)
        
        # Create features list
        features_list = df.drop("price", axis=1).to_dict(orient="records")
        
        # Get explanation
        explanation = await explainability.explain(
            model_id=model_id,
            features=features_list,
            method="shap"
        )
        
        logger.info(f"SHAP explanation generated")
        
        # Visualize explanation - bar plot
        visualization_bar = visualization.visualize_shap(
            explanation=explanation,
            plot_type="bar",
            top_n=10,
            title=f"SHAP Values for {model_id}"
        )
        
        # Save visualization
        img_data = base64.b64decode(visualization_bar)
        with open("data/shap_bar.png", "wb") as f:
            f.write(img_data)
        
        logger.info("SHAP bar plot saved to data/shap_bar.png")
        
        # Visualize explanation - beeswarm plot
        visualization_beeswarm = visualization.visualize_shap(
            explanation=explanation,
            plot_type="beeswarm",
            top_n=10,
            title=f"SHAP Summary for {model_id}"
        )
        
        # Save visualization
        img_data = base64.b64decode(visualization_beeswarm)
        with open("data/shap_beeswarm.png", "wb") as f:
            f.write(img_data)
        
        logger.info("SHAP beeswarm plot saved to data/shap_beeswarm.png")
        
        return explanation
    
    except ImportError:
        logger.warning("SHAP not installed, skipping SHAP explainability demonstration")
        return None

async def demonstrate_lime(model_id, model_registry, model_loader):
    """Demonstrate LIME explainability."""
    try:
        import lime
        logger.info("Demonstrating LIME explainability...")
        
        # Create explainability instance
        explainability = ModelExplainability(
            model_registry=model_registry,
            model_loader=model_loader
        )
        
        # Create visualization instance
        visualization = ExplainabilityVisualization()
        
        # Generate sample data
        df = generate_sample_data(num_samples=1)
        
        # Create features dictionary
        features = df.iloc[0].drop("price").to_dict()
        
        # Get explanation
        explanation = await explainability.explain(
            model_id=model_id,
            features=features,
            method="lime",
            params={"num_samples": 1000}
        )
        
        logger.info(f"LIME explanation generated")
        
        # Visualize explanation
        visualization_img = visualization.visualize_lime(
            explanation=explanation,
            instance_idx=0,
            top_n=10,
            title=f"LIME Explanation for {model_id}"
        )
        
        # Save visualization
        img_data = base64.b64decode(visualization_img)
        with open("data/lime_explanation.png", "wb") as f:
            f.write(img_data)
        
        logger.info("LIME explanation visualization saved to data/lime_explanation.png")
        
        return explanation
    
    except ImportError:
        logger.warning("LIME not installed, skipping LIME explainability demonstration")
        return None

async def demonstrate_explanation_report(model_id, model_registry, model_loader):
    """Demonstrate comprehensive explanation report."""
    logger.info("Demonstrating comprehensive explanation report...")
    
    # Create explainability instance
    explainability = ModelExplainability(
        model_registry=model_registry,
        model_loader=model_loader
    )
    
    # Create visualization instance
    visualization = ExplainabilityVisualization()
    
    # Generate sample data
    df = generate_sample_data(num_samples=1)
    
    # Create features dictionary
    features = df.iloc[0].drop("price").to_dict()
    
    # Get supported methods
    supported_methods = await explainability.get_supported_methods(model_id)
    logger.info(f"Supported explainability methods: {supported_methods}")
    
    # Generate explanation report
    report = await explainability.generate_explanation_report(
        model_id=model_id,
        features=features,
        methods=supported_methods
    )
    
    logger.info(f"Explanation report generated")
    
    # Visualize explanation report
    visualizations = visualization.visualize_explanation_report(
        report=report,
        top_n=10
    )
    
    # Save visualizations
    for method, vis_img in visualizations.items():
        img_data = base64.b64decode(vis_img)
        with open(f"data/report_{method}.png", "wb") as f:
            f.write(img_data)
    
    logger.info(f"Explanation report visualizations saved to data/report_*.png")
    
    return report

async def demonstrate_model_service_client():
    """Demonstrate explainability using the model service client."""
    logger.info("Demonstrating explainability using the model service client...")
    
    # Create model service client
    client = ModelServiceClient(base_url="http://localhost:8506")
    
    # Get available models
    models = await client.list_models()
    
    if not models:
        logger.warning("No models available, skipping client demonstration")
        return
    
    # Use the first model
    model_id = models[0]["model_id"]
    
    # Generate sample data
    df = generate_sample_data(num_samples=1)
    
    # Create features dictionary
    features = df.iloc[0].drop("price").to_dict()
    
    # Get supported methods
    methods = await client.get_supported_explainability_methods(model_id)
    logger.info(f"Supported explainability methods: {methods}")
    
    # Get explanation
    explanation = await client.explain_prediction(
        model_id=model_id,
        features=features,
        method="feature_importance"
    )
    
    logger.info(f"Explanation received from model service")
    
    # Get explanation visualization
    visualization = await client.visualize_explanation(
        explanation=explanation,
        method="feature_importance",
        top_n=10,
        title=f"Feature Importance for {model_id}"
    )
    
    # Save visualization
    img_data = base64.b64decode(visualization["visualization"])
    with open("data/client_feature_importance.png", "wb") as f:
        f.write(img_data)
    
    logger.info("Client feature importance visualization saved to data/client_feature_importance.png")
    
    # Generate explanation report
    report = await client.generate_explanation_report(
        model_id=model_id,
        features=features,
        methods=["feature_importance"]
    )
    
    logger.info(f"Explanation report received from model service")
    
    # Visualize explanation report
    report_visualizations = await client.visualize_explanation_report(
        report=report,
        top_n=10
    )
    
    # Save visualizations
    for method, vis_img in report_visualizations["visualizations"].items():
        img_data = base64.b64decode(vis_img)
        with open(f"data/client_report_{method}.png", "wb") as f:
            f.write(img_data)
    
    logger.info(f"Client explanation report visualizations saved to data/client_report_*.png")

async def main():
    """Main function."""
    # Create data directory if it doesn't exist
    os.makedirs("data", exist_ok=True)
    
    # Load sample model
    model_id, model_registry, model_loader = await load_sample_model()
    
    # Demonstrate feature importance
    await demonstrate_feature_importance(model_id, model_registry, model_loader)
    
    # Demonstrate SHAP
    await demonstrate_shap(model_id, model_registry, model_loader)
    
    # Demonstrate LIME
    await demonstrate_lime(model_id, model_registry, model_loader)
    
    # Demonstrate explanation report
    await demonstrate_explanation_report(model_id, model_registry, model_loader)
    
    # Demonstrate model service client
    # Note: This requires the model service to be running
    # Uncomment the following line to run this demonstration
    # await demonstrate_model_service_client()
    
    logger.info("Explainability example completed")

if __name__ == "__main__":
    asyncio.run(main())
