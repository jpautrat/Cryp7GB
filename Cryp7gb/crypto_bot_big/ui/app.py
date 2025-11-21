#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
Flask application for the cryptocurrency trading system dashboard.
"""

import os
import json
import logging
import datetime
import threading
import time
from flask import Flask, render_template, jsonify, request
from flask_socketio import SocketIO
import sys

# Add parent directory to path to import from project
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Import project modules
from models.model_manager import ModelManager
from models.risk_management import RiskManager

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'crypto_trading_dashboard_secret'
socketio = SocketIO(app, cors_allowed_origins="*")

# Global variables
model_manager = None
risk_manager = None
trading_data = {
    "portfolio_value": [],
    "trades": [],
    "predictions": [],
    "model_performance": {}
}

# Mock data for initial development
def generate_mock_data():
    """Generate mock data for initial UI development."""
    # Portfolio value history (last 30 days)
    base_value = 10000.0
    for i in range(30):
        day = datetime.datetime.now() - datetime.timedelta(days=30-i)
        change = (i / 30) * 2000 + (hash(str(day)) % 500) - 250
        trading_data["portfolio_value"].append({
            "timestamp": day.strftime("%Y-%m-%d"),
            "value": base_value + change
        })
    
    # Recent trades
    symbols = ["BTC/USD", "ETH/USD", "XRP/USD", "LTC/USD"]
    for i in range(10):
        day = datetime.datetime.now() - datetime.timedelta(days=i)
        symbol = symbols[i % len(symbols)]
        side = "buy" if i % 3 != 0 else "sell"
        price = 30000 - (i * 1000) if symbol == "BTC/USD" else 2000 - (i * 100)
        amount = 0.1 if symbol == "BTC/USD" else 1.5
        trading_data["trades"].append({
            "timestamp": day.strftime("%Y-%m-%d %H:%M:%S"),
            "symbol": symbol,
            "side": side,
            "price": price,
            "amount": amount,
            "value": price * amount,
            "fee": price * amount * 0.001
        })
    
    # Recent predictions
    for i in range(20):
        timestamp = datetime.datetime.now() - datetime.timedelta(hours=i)
        signal = 1 if i % 3 == 0 else 0
        confidence = 0.7 + (hash(str(timestamp)) % 20) / 100
        trading_data["predictions"].append({
            "timestamp": timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "signal": signal,
            "confidence": confidence,
            "models_used": 3,
            "model_predictions": {
                "transformer": 1 if i % 2 == 0 else 0,
                "lstm": 1 if i % 3 == 0 else 0,
                "random_forest": 1 if i % 4 == 0 else 0
            },
            "model_confidences": {
                "transformer": 0.8 + (hash(str(timestamp)) % 15) / 100,
                "lstm": 0.75 + (hash(str(timestamp)) % 20) / 100,
                "random_forest": 0.7 + (hash(str(timestamp)) % 25) / 100
            }
        })
    
    # Model performance
    models = ["transformer", "lstm", "random_forest"]
    for model in models:
        accuracy_history = []
        for i in range(20):
            day = datetime.datetime.now() - datetime.timedelta(days=20-i)
            accuracy = 0.5 + (i / 40) + (hash(str(day) + model) % 20) / 100
            accuracy_history.append({
                "timestamp": day.strftime("%Y-%m-%d"),
                "accuracy": min(accuracy, 0.95)
            })
        trading_data["model_performance"][model] = {
            "accuracy_history": accuracy_history,
            "current_accuracy": accuracy_history[-1]["accuracy"],
            "current_weight": 0.33
        }

# Initialize application
def init_app():
    """Initialize the application."""
    global model_manager, risk_manager
    
    logger.info("Initializing dashboard application...")
    
    # Load configuration
    config_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config.json")
    if os.path.exists(config_path):
        logger.info(f"Loading configuration from {config_path}")
        try:
            # Initialize model manager
            model_manager = ModelManager(config_path=config_path)
            logger.info(f"Model manager initialized with {len(model_manager.models)} models")
            
            # Initialize risk manager
            risk_manager = RiskManager(config_path=config_path)
            logger.info("Risk manager initialized")
            
            # Start data update thread
            threading.Thread(target=update_data_thread, daemon=True).start()
            logger.info("Data update thread started")
            
        except Exception as e:
            logger.error(f"Error initializing application: {e}")
            # Generate mock data for development
            generate_mock_data()
    else:
        logger.warning(f"Configuration file not found: {config_path}")
        # Generate mock data for development
        generate_mock_data()

def update_data_thread():
    """Thread to update data periodically."""
    while True:
        try:
            # Update model metrics
            if model_manager:
                metrics = model_manager.get_metrics(include_history=True, window_hours=24)
                
                # Update model performance data
                for model_name, model_metrics in metrics.get("model_metrics", {}).items():
                    if model_name not in trading_data["model_performance"]:
                        trading_data["model_performance"][model_name] = {
                            "accuracy_history": [],
                            "current_accuracy": 0,
                            "current_weight": 0
                        }
                    
                    # Update current accuracy and weight
                    trading_data["model_performance"][model_name]["current_accuracy"] = model_metrics.get("accuracy", 0)
                    trading_data["model_performance"][model_name]["current_weight"] = metrics.get("model_weights", {}).get(model_name, 0)
                
                # Emit updated data to clients
                socketio.emit('model_update', trading_data["model_performance"])
            
            # Sleep for a while
            time.sleep(60)
            
        except Exception as e:
            logger.error(f"Error in update thread: {e}")
            time.sleep(60)

# Routes
@app.route('/')
def index():
    """Render the main dashboard page."""
    return render_template('index.html')

@app.route('/portfolio')
def portfolio():
    """Render the portfolio page."""
    return render_template('portfolio.html')

@app.route('/models')
def models():
    """Render the models page."""
    return render_template('models.html')

@app.route('/trades')
def trades():
    """Render the trades page."""
    return render_template('trades.html')

@app.route('/settings')
def settings():
    """Render the settings page."""
    return render_template('settings.html')

# API endpoints
@app.route('/api/portfolio')
def api_portfolio():
    """Return portfolio data."""
    return jsonify({
        "portfolio_value": trading_data["portfolio_value"],
        "current_value": trading_data["portfolio_value"][-1]["value"] if trading_data["portfolio_value"] else 0
    })

@app.route('/api/trades')
def api_trades():
    """Return trades data."""
    return jsonify({
        "trades": trading_data["trades"]
    })

@app.route('/api/predictions')
def api_predictions():
    """Return prediction data."""
    return jsonify({
        "predictions": trading_data["predictions"]
    })

@app.route('/api/models')
def api_models():
    """Return model performance data."""
    return jsonify({
        "model_performance": trading_data["model_performance"]
    })

@app.route('/api/system_status')
def api_system_status():
    """Return system status."""
    if model_manager:
        metrics = model_manager.get_metrics()
        return jsonify({
            "status": "running",
            "models_loaded": metrics.get("models_loaded", 0),
            "active_models": metrics.get("active_models", 0),
            "prediction_count": metrics.get("prediction_count", 0),
            "avg_prediction_time": metrics.get("avg_prediction_time", 0),
            "device": metrics.get("device", "cpu"),
            "gpu_enabled": metrics.get("gpu_enabled", False)
        })
    else:
        return jsonify({
            "status": "development",
            "models_loaded": 3,
            "active_models": 3,
            "prediction_count": 1000,
            "avg_prediction_time": 0.015,
            "device": "cpu",
            "gpu_enabled": False
        })

# Socket.IO events
@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    logger.info(f"Client connected: {request.sid}")

@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    logger.info(f"Client disconnected: {request.sid}")

# Initialize the application
init_app()

# Run the application
if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
