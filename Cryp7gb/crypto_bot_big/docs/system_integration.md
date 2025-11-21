# System Integration Guide

This document describes how the different microservices in the institutional-grade cryptocurrency trading system interact with each other.

> **Note**: For enhanced system integration features, see the [Enhanced System Integration Guide](system_integration_enhanced.md).

## Architecture Overview

The system is built using a microservice architecture, with each service responsible for a specific domain:

- **Market Data Service**: Collects and processes market data from exchanges
- **Feature Service**: Generates features for machine learning models
- **Model Service**: Manages machine learning models, including training, versioning, and inference
- **Strategy Service**: Executes trading strategies based on model predictions
- **Risk Service**: Manages risk and position sizing
- **Portfolio Service**: Manages the trading portfolio
- **Execution Service**: Executes trades on exchanges
- **API Gateway**: Provides a unified API for external clients
- **Web Service**: Serves the web-based UI
- **Monitor Service**: Monitors system health and performance
- **Service Registry**: Manages service discovery and registration

## Communication Patterns

The services communicate with each other using two primary patterns:

1. **Synchronous Communication**: Using HTTP/REST APIs for request-response interactions
2. **Asynchronous Communication**: Using a message bus (Kafka) for event-driven interactions

### Synchronous Communication

Services expose REST APIs that other services can call directly. This is used for:

- Immediate responses needed for UI interactions
- Direct queries for specific data
- Administrative operations

Example: The Strategy Service calling the Model Service to get a prediction.

### Asynchronous Communication

Services publish messages to topics on the message bus, and other services subscribe to these topics. This is used for:

- Event notifications
- Data streaming
- Decoupled operations
- High-throughput processing

Example: The Market Data Service publishing new market data, which the Feature Service consumes to generate features.

## Service Registry

The Service Registry is a central component that manages service discovery and registration. Services register themselves with the registry when they start up, and other services can discover them by querying the registry.

### Registration Process

1. When a service starts, it registers itself with the Service Registry
2. The registration includes the service name, host, port, and health check URL
3. The service sends heartbeats to the registry to indicate it's still alive
4. If a service fails to send heartbeats, it's marked as unhealthy

### Discovery Process

1. When a service needs to communicate with another service, it queries the Service Registry
2. The registry returns a list of healthy instances of the requested service
3. The service can then choose an instance to communicate with (e.g., using load balancing)

## Message Bus

The Message Bus (Kafka) is used for asynchronous communication between services. It provides:

- Reliable message delivery
- Message persistence
- High throughput
- Topic-based routing

### Topics

The system uses the following topics:

- `market_data`: Market data from exchanges
- `market_data.ticker`: Real-time ticker data
- `market_data.orderbook`: Order book updates
- `market_data.trades`: Trade updates
- `feature_data`: Generated features for models
- `model_predict`: Prediction requests
- `model_predict_result`: Prediction results
- `model_metrics`: Model performance metrics
- `model_control`: Control messages for models
- `model_monitoring`: Monitoring messages for models
- `model_service`: General messages for the model service
- `trading_signals`: Trading signals from strategies
- `strategy_control`: Control messages for strategies
- `risk_alerts`: Risk alerts
- `execution_orders`: Orders to execute
- `execution_status`: Order execution status
- `system_metrics`: System performance metrics

### Message Format

Messages are JSON objects with the following structure:

```json
{
    "type": "message_type",
    "request_id": "unique_request_id",
    "timestamp": 1234567890.123,
    "data": {
        // Message-specific data
    },
    "response_topic": "response_topic"
}
```

## Integration Examples

### Model Service Integration

The Model Service integrates with other services in the following ways:

1. **Feature Service**: The Feature Service sends feature data to the Model Service for prediction
2. **Strategy Service**: The Strategy Service requests predictions from the Model Service
3. **Monitor Service**: The Monitor Service collects metrics from the Model Service
4. **Web Service**: The Web Service provides a UI for managing models

#### Example: Strategy Service requesting a prediction

1. The Strategy Service sends a prediction request to the Model Service:

```python
await message_bus.publish(
    topic="model_predict",
    message={
        "request_id": "unique_request_id",
        "model_id": "model_id",
        "features": features,
        "batch": False
    }
)
```

2. The Model Service processes the request and publishes the result:

```python
await message_bus.publish(
    topic="model_predict_result",
    message={
        "request_id": "unique_request_id",
        "model_id": "model_id",
        "prediction": prediction,
        "status": "success"
    }
)
```

3. The Strategy Service receives the prediction result and generates trading signals.

### Feature Service Integration

The Feature Service integrates with other services in the following ways:

1. **Market Data Service**: The Market Data Service sends market data to the Feature Service
2. **Model Service**: The Feature Service sends feature data to the Model Service
3. **Strategy Service**: The Strategy Service can request feature generation from the Feature Service

#### Example: Market Data Service sending market data

1. The Market Data Service publishes market data:

```python
await message_bus.publish(
    topic="market_data",
    message={
        "type": "ohlcv",
        "symbol": "BTC/USD",
        "exchange": "kraken",
        "timestamp": 1234567890.123,
        "data": {
            "open": 50000.0,
            "high": 51000.0,
            "low": 49500.0,
            "close": 50500.0,
            "volume": 1000.0
        }
    }
)
```

2. The Feature Service consumes the market data and generates features:

```python
await message_bus.publish(
    topic="feature_data",
    message={
        "type": "technical_indicators",
        "symbol": "BTC/USD",
        "timestamp": 1234567890.123,
        "data": {
            "rsi": 65.5,
            "macd": 100.5,
            "macd_signal": 90.2,
            "macd_hist": 10.3,
            "bb_upper": 51500.0,
            "bb_middle": 50500.0,
            "bb_lower": 49500.0
        }
    }
)
```

## Deployment Considerations

### Service Dependencies

Services have dependencies on each other, and the system must be started in the correct order:

1. Service Registry
2. Message Bus
3. Market Data Service
4. Feature Service
5. Model Service
6. Strategy Service
7. Risk Service
8. Portfolio Service
9. Execution Service
10. API Gateway
11. Web Service
12. Monitor Service

### Health Checks

Each service provides a health check endpoint that returns the service's health status. The Service Registry uses these health checks to determine if a service is healthy.

Example health check response:

```json
{
    "status": "healthy",
    "uptime": 3600,
    "version": "1.0.0",
    "dependencies": {
        "database": "healthy",
        "message_bus": "healthy",
        "service_registry": "healthy"
    }
}
```

### Fault Tolerance

The system is designed to be fault-tolerant:

- Services can be restarted without affecting the overall system
- The message bus provides message persistence and delivery guarantees
- The service registry handles service discovery and health monitoring
- Services implement circuit breakers to handle failures in dependent services

## Example Code

See the following examples for more details on how to integrate with the system:

- `examples/strategy_model_integration.py`: Example of Strategy Service integration with Model Service
- `examples/model_service_integration.py`: Example of Model Service integration with other services
- `examples/versioning_lifecycle_example.py`: Example of Model Versioning and Lifecycle Management
- `examples/client_versioning_lifecycle.py`: Example of using the Model Service Client for Versioning and Lifecycle Management
