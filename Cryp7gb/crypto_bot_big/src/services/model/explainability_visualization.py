"""
Explainability Visualization for Institutional Crypto Trading System

This module implements visualization functionality for model explanations.
"""

import logging
import os
import base64
import io
from typing import Dict, List, Optional, Union, Any
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ExplainabilityVisualization:
    """
    Visualization functionality for model explanations.
    """
    
    def __init__(self, config: Optional[Dict] = None):
        """
        Initialize the explainability visualization.
        
        Args:
            config: Configuration dictionary
        """
        self.config = config or {}
        
        # Set default style
        plt.style.use('seaborn-v0_8-darkgrid')
        
        # Set default figure size
        plt.rcParams['figure.figsize'] = (10, 6)
        
        # Set default font size
        plt.rcParams['font.size'] = 12
        
        # Set default DPI
        plt.rcParams['figure.dpi'] = 100
    
    def visualize_feature_importance(
        self,
        explanation: Dict,
        top_n: int = 10,
        title: Optional[str] = None,
        color: str = 'blue',
        sort: bool = True
    ) -> str:
        """
        Visualize feature importance explanation.
        
        Args:
            explanation: Feature importance explanation
            top_n: Number of top features to show
            title: Plot title
            color: Bar color
            sort: Whether to sort features by importance
            
        Returns:
            str: Base64-encoded PNG image
        """
        # Extract feature importance
        feature_importance = explanation.get("feature_importance", {})
        
        # Convert to DataFrame
        df = pd.DataFrame({
            'Feature': list(feature_importance.keys()),
            'Importance': list(feature_importance.values())
        })
        
        # Sort by importance if requested
        if sort:
            df = df.sort_values('Importance', ascending=False)
        
        # Select top N features
        if len(df) > top_n:
            df = df.head(top_n)
        
        # Create figure
        fig, ax = plt.subplots()
        
        # Create horizontal bar plot
        bars = ax.barh(df['Feature'], df['Importance'], color=color)
        
        # Add values to bars
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.01,
                bar.get_y() + bar.get_height() / 2,
                f'{width:.3f}',
                ha='left',
                va='center'
            )
        
        # Set title
        if title:
            ax.set_title(title)
        else:
            ax.set_title(f'Top {top_n} Feature Importance')
        
        # Set labels
        ax.set_xlabel('Importance')
        ax.set_ylabel('Feature')
        
        # Adjust layout
        plt.tight_layout()
        
        # Convert to base64-encoded PNG
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        plt.close(fig)
        
        # Encode as base64
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        
        return img_str
    
    def visualize_shap(
        self,
        explanation: Dict,
        plot_type: str = 'bar',
        top_n: int = 10,
        title: Optional[str] = None
    ) -> str:
        """
        Visualize SHAP explanation.
        
        Args:
            explanation: SHAP explanation
            plot_type: Type of plot ('bar', 'beeswarm', 'waterfall')
            top_n: Number of top features to show
            title: Plot title
            
        Returns:
            str: Base64-encoded PNG image
        """
        try:
            import shap
        except ImportError:
            raise ValueError("SHAP not installed, please install it with 'pip install shap'")
        
        # Extract SHAP values and feature names
        shap_values = np.array(explanation.get("shap_values", []))
        feature_names = explanation.get("feature_names", [])
        
        # Create figure
        fig, ax = plt.subplots()
        
        if plot_type == 'bar':
            # Calculate mean absolute SHAP values
            mean_abs_shap = np.mean(np.abs(shap_values), axis=0)
            
            # Create DataFrame
            df = pd.DataFrame({
                'Feature': feature_names,
                'SHAP Value': mean_abs_shap
            })
            
            # Sort by SHAP value
            df = df.sort_values('SHAP Value', ascending=False)
            
            # Select top N features
            if len(df) > top_n:
                df = df.head(top_n)
            
            # Create horizontal bar plot
            bars = ax.barh(df['Feature'], df['SHAP Value'], color='blue')
            
            # Add values to bars
            for bar in bars:
                width = bar.get_width()
                ax.text(
                    width + 0.01,
                    bar.get_y() + bar.get_height() / 2,
                    f'{width:.3f}',
                    ha='left',
                    va='center'
                )
            
            # Set title
            if title:
                ax.set_title(title)
            else:
                ax.set_title(f'Top {top_n} Features by Mean |SHAP Value|')
            
            # Set labels
            ax.set_xlabel('Mean |SHAP Value|')
            ax.set_ylabel('Feature')
        
        elif plot_type == 'beeswarm':
            # Create a temporary file for the SHAP plot
            temp_file = io.BytesIO()
            
            # Create SHAP summary plot
            plt.figure()
            shap.summary_plot(
                shap_values,
                feature_names=feature_names,
                max_display=top_n,
                show=False
            )
            
            # Set title
            if title:
                plt.title(title)
            else:
                plt.title(f'SHAP Summary Plot (Top {top_n} Features)')
            
            # Save to temporary file
            plt.savefig(temp_file, format='png', bbox_inches='tight')
            plt.close()
            
            # Encode as base64
            temp_file.seek(0)
            img_str = base64.b64encode(temp_file.read()).decode('utf-8')
            
            return img_str
        
        elif plot_type == 'waterfall':
            # Only works for a single instance
            if shap_values.shape[0] != 1:
                raise ValueError("Waterfall plot only works for a single instance")
            
            # Create a temporary file for the SHAP plot
            temp_file = io.BytesIO()
            
            # Create SHAP waterfall plot
            plt.figure()
            shap.plots.waterfall(
                shap.Explanation(
                    values=shap_values[0],
                    base_values=explanation.get("expected_value", 0),
                    feature_names=feature_names
                ),
                max_display=top_n,
                show=False
            )
            
            # Set title
            if title:
                plt.title(title)
            else:
                plt.title(f'SHAP Waterfall Plot (Top {top_n} Features)')
            
            # Save to temporary file
            plt.savefig(temp_file, format='png', bbox_inches='tight')
            plt.close()
            
            # Encode as base64
            temp_file.seek(0)
            img_str = base64.b64encode(temp_file.read()).decode('utf-8')
            
            return img_str
        
        else:
            raise ValueError(f"Unsupported plot type: {plot_type}")
        
        # Adjust layout
        plt.tight_layout()
        
        # Convert to base64-encoded PNG
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        plt.close(fig)
        
        # Encode as base64
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        
        return img_str
    
    def visualize_lime(
        self,
        explanation: Dict,
        instance_idx: int = 0,
        top_n: int = 10,
        title: Optional[str] = None,
        color_positive: str = 'green',
        color_negative: str = 'red'
    ) -> str:
        """
        Visualize LIME explanation.
        
        Args:
            explanation: LIME explanation
            instance_idx: Index of the instance to visualize
            top_n: Number of top features to show
            title: Plot title
            color_positive: Color for positive contributions
            color_negative: Color for negative contributions
            
        Returns:
            str: Base64-encoded PNG image
        """
        # Extract explanations
        explanations = explanation.get("explanations", [])
        
        # Check if instance exists
        if instance_idx >= len(explanations):
            raise ValueError(f"Instance index {instance_idx} out of range")
        
        # Get explanation for the specified instance
        instance_explanation = explanations[instance_idx]
        
        # Extract feature importance
        feature_importance = instance_explanation.get("feature_importance", {})
        
        # Convert to DataFrame
        df = pd.DataFrame({
            'Feature': list(feature_importance.keys()),
            'Contribution': list(feature_importance.values())
        })
        
        # Sort by absolute contribution
        df['Abs_Contribution'] = df['Contribution'].abs()
        df = df.sort_values('Abs_Contribution', ascending=False)
        
        # Select top N features
        if len(df) > top_n:
            df = df.head(top_n)
        
        # Create figure
        fig, ax = plt.subplots()
        
        # Create horizontal bar plot with different colors for positive and negative contributions
        bars = ax.barh(
            df['Feature'],
            df['Contribution'],
            color=[color_positive if x >= 0 else color_negative for x in df['Contribution']]
        )
        
        # Add values to bars
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.01 if width >= 0 else width - 0.01,
                bar.get_y() + bar.get_height() / 2,
                f'{width:.3f}',
                ha='left' if width >= 0 else 'right',
                va='center'
            )
        
        # Set title
        if title:
            ax.set_title(title)
        else:
            ax.set_title(f'LIME Explanation (Instance {instance_idx})')
        
        # Set labels
        ax.set_xlabel('Contribution')
        ax.set_ylabel('Feature')
        
        # Add intercept as text
        intercept = instance_explanation.get("intercept", 0)
        ax.text(
            0.02,
            0.02,
            f'Intercept: {intercept:.3f}',
            transform=ax.transAxes
        )
        
        # Adjust layout
        plt.tight_layout()
        
        # Convert to base64-encoded PNG
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        plt.close(fig)
        
        # Encode as base64
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        
        return img_str
    
    def visualize_integrated_gradients(
        self,
        explanation: Dict,
        instance_idx: int = 0,
        top_n: int = 10,
        title: Optional[str] = None,
        color_positive: str = 'green',
        color_negative: str = 'red'
    ) -> str:
        """
        Visualize Integrated Gradients explanation.
        
        Args:
            explanation: Integrated Gradients explanation
            instance_idx: Index of the instance to visualize
            top_n: Number of top features to show
            title: Plot title
            color_positive: Color for positive attributions
            color_negative: Color for negative attributions
            
        Returns:
            str: Base64-encoded PNG image
        """
        # Extract attributions and feature names
        attributions = np.array(explanation.get("attributions", []))
        feature_names = explanation.get("feature_names", [])
        
        # Check if instance exists
        if instance_idx >= attributions.shape[0]:
            raise ValueError(f"Instance index {instance_idx} out of range")
        
        # Get attributions for the specified instance
        instance_attributions = attributions[instance_idx]
        
        # Create DataFrame
        df = pd.DataFrame({
            'Feature': feature_names,
            'Attribution': instance_attributions
        })
        
        # Sort by absolute attribution
        df['Abs_Attribution'] = df['Attribution'].abs()
        df = df.sort_values('Abs_Attribution', ascending=False)
        
        # Select top N features
        if len(df) > top_n:
            df = df.head(top_n)
        
        # Create figure
        fig, ax = plt.subplots()
        
        # Create horizontal bar plot with different colors for positive and negative attributions
        bars = ax.barh(
            df['Feature'],
            df['Attribution'],
            color=[color_positive if x >= 0 else color_negative for x in df['Attribution']]
        )
        
        # Add values to bars
        for bar in bars:
            width = bar.get_width()
            ax.text(
                width + 0.01 if width >= 0 else width - 0.01,
                bar.get_y() + bar.get_height() / 2,
                f'{width:.3f}',
                ha='left' if width >= 0 else 'right',
                va='center'
            )
        
        # Set title
        if title:
            ax.set_title(title)
        else:
            ax.set_title(f'Integrated Gradients Explanation (Instance {instance_idx})')
        
        # Set labels
        ax.set_xlabel('Attribution')
        ax.set_ylabel('Feature')
        
        # Adjust layout
        plt.tight_layout()
        
        # Convert to base64-encoded PNG
        buf = io.BytesIO()
        plt.savefig(buf, format='png')
        plt.close(fig)
        
        # Encode as base64
        buf.seek(0)
        img_str = base64.b64encode(buf.read()).decode('utf-8')
        
        return img_str
    
    def visualize_explanation_report(
        self,
        report: Dict,
        top_n: int = 10,
        include_methods: Optional[List[str]] = None
    ) -> Dict[str, str]:
        """
        Visualize a comprehensive explanation report.
        
        Args:
            report: Explanation report
            top_n: Number of top features to show
            include_methods: List of methods to include in visualization
            
        Returns:
            Dict[str, str]: Dictionary of base64-encoded PNG images
        """
        # Extract explanations
        explanations = report.get("explanations", {})
        
        # Filter methods if specified
        if include_methods:
            explanations = {k: v for k, v in explanations.items() if k in include_methods}
        
        # Create visualizations for each method
        visualizations = {}
        
        for method, explanation in explanations.items():
            # Skip if there was an error
            if "error" in explanation:
                continue
            
            try:
                if method == "feature_importance":
                    vis = self.visualize_feature_importance(
                        explanation,
                        top_n=top_n,
                        title=f"Feature Importance for {report.get('model_id', 'Unknown Model')}"
                    )
                    visualizations[method] = vis
                
                elif method == "shap":
                    # Create bar plot
                    vis_bar = self.visualize_shap(
                        explanation,
                        plot_type="bar",
                        top_n=top_n,
                        title=f"SHAP Values for {report.get('model_id', 'Unknown Model')}"
                    )
                    visualizations[f"{method}_bar"] = vis_bar
                    
                    # Create beeswarm plot
                    vis_beeswarm = self.visualize_shap(
                        explanation,
                        plot_type="beeswarm",
                        top_n=top_n,
                        title=f"SHAP Summary for {report.get('model_id', 'Unknown Model')}"
                    )
                    visualizations[f"{method}_beeswarm"] = vis_beeswarm
                    
                    # Create waterfall plot if only one instance
                    shap_values = np.array(explanation.get("shap_values", []))
                    if shap_values.shape[0] == 1:
                        vis_waterfall = self.visualize_shap(
                            explanation,
                            plot_type="waterfall",
                            top_n=top_n,
                            title=f"SHAP Waterfall for {report.get('model_id', 'Unknown Model')}"
                        )
                        visualizations[f"{method}_waterfall"] = vis_waterfall
                
                elif method == "lime":
                    # Create visualization for each instance
                    explanations_list = explanation.get("explanations", [])
                    for i, _ in enumerate(explanations_list):
                        vis = self.visualize_lime(
                            explanation,
                            instance_idx=i,
                            top_n=top_n,
                            title=f"LIME Explanation for {report.get('model_id', 'Unknown Model')} (Instance {i})"
                        )
                        visualizations[f"{method}_instance_{i}"] = vis
                
                elif method == "integrated_gradients":
                    # Create visualization for each instance
                    attributions = np.array(explanation.get("attributions", []))
                    for i in range(min(3, attributions.shape[0])):  # Limit to 3 instances
                        vis = self.visualize_integrated_gradients(
                            explanation,
                            instance_idx=i,
                            top_n=top_n,
                            title=f"Integrated Gradients for {report.get('model_id', 'Unknown Model')} (Instance {i})"
                        )
                        visualizations[f"{method}_instance_{i}"] = vis
            
            except Exception as e:
                logger.error(f"Error visualizing explanation for method {method}: {e}")
        
        return visualizations
