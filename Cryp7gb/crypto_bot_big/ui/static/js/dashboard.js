// Dashboard JavaScript

// Initialize charts and data when the DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize Socket.IO
    const socket = io();
    
    // Socket.IO event handlers
    socket.on('connect', function() {
        console.log('Connected to server');
        updateSystemStatus('connected');
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
        updateSystemStatus('disconnected');
    });
    
    socket.on('model_update', function(data) {
        console.log('Received model update:', data);
        updateModelPerformance(data);
    });
    
    // Fetch initial data
    fetchPortfolioData();
    fetchTradesData();
    fetchPredictionsData();
    fetchModelsData();
    fetchSystemStatus();
    
    // Set up refresh intervals
    setInterval(fetchPortfolioData, 60000); // Every minute
    setInterval(fetchTradesData, 30000); // Every 30 seconds
    setInterval(fetchPredictionsData, 30000); // Every 30 seconds
    setInterval(fetchSystemStatus, 30000); // Every 30 seconds
});

// Chart objects
let portfolioChart = null;
let modelPerformanceChart = null;

// Fetch portfolio data
function fetchPortfolioData() {
    fetch('/api/portfolio')
        .then(response => response.json())
        .then(data => {
            updatePortfolioValue(data);
            updatePortfolioChart(data.portfolio_value);
        })
        .catch(error => console.error('Error fetching portfolio data:', error));
}

// Fetch trades data
function fetchTradesData() {
    fetch('/api/trades')
        .then(response => response.json())
        .then(data => {
            updateRecentTrades(data.trades);
            updateOpenPositions(data.trades);
        })
        .catch(error => console.error('Error fetching trades data:', error));
}

// Fetch predictions data
function fetchPredictionsData() {
    fetch('/api/predictions')
        .then(response => response.json())
        .then(data => {
            updateRecentPredictions(data.predictions);
        })
        .catch(error => console.error('Error fetching predictions data:', error));
}

// Fetch models data
function fetchModelsData() {
    fetch('/api/models')
        .then(response => response.json())
        .then(data => {
            updateModelPerformance(data.model_performance);
        })
        .catch(error => console.error('Error fetching models data:', error));
}

// Fetch system status
function fetchSystemStatus() {
    fetch('/api/system_status')
        .then(response => response.json())
        .then(data => {
            updateSystemStatusDisplay(data);
        })
        .catch(error => console.error('Error fetching system status:', error));
}

// Update portfolio value display
function updatePortfolioValue(data) {
    const portfolioValueElement = document.getElementById('portfolio-value');
    const portfolioChangeElement = document.getElementById('portfolio-change');
    
    if (portfolioValueElement && data.current_value) {
        portfolioValueElement.textContent = formatCurrency(data.current_value);
    }
    
    if (portfolioChangeElement && data.portfolio_value && data.portfolio_value.length >= 2) {
        const currentValue = data.portfolio_value[data.portfolio_value.length - 1].value;
        const previousValue = data.portfolio_value[data.portfolio_value.length - 2].value;
        const changePercent = ((currentValue - previousValue) / previousValue) * 100;
        
        const changeText = `${changePercent >= 0 ? '+' : ''}${changePercent.toFixed(2)}% (24h)`;
        portfolioChangeElement.textContent = changeText;
        portfolioChangeElement.className = `card-text ${changePercent >= 0 ? 'text-success' : 'text-danger'}`;
    }
}

// Update portfolio chart
function updatePortfolioChart(portfolioData) {
    const ctx = document.getElementById('portfolio-chart');
    
    if (!ctx) return;
    
    const labels = portfolioData.map(item => item.timestamp);
    const values = portfolioData.map(item => item.value);
    
    if (portfolioChart) {
        portfolioChart.data.labels = labels;
        portfolioChart.data.datasets[0].data = values;
        portfolioChart.update();
    } else {
        portfolioChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: [{
                    label: 'Portfolio Value',
                    data: values,
                    backgroundColor: 'rgba(54, 162, 235, 0.2)',
                    borderColor: 'rgba(54, 162, 235, 1)',
                    borderWidth: 2,
                    tension: 0.1,
                    fill: true
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Value: ${formatCurrency(context.raw)}`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        beginAtZero: false,
                        ticks: {
                            callback: function(value) {
                                return formatCurrency(value);
                            }
                        }
                    }
                }
            }
        });
    }
}

// Update recent trades table
function updateRecentTrades(trades) {
    const tradesTableBody = document.getElementById('recent-trades');
    
    if (!tradesTableBody) return;
    
    // Sort trades by timestamp (newest first)
    trades.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    // Take only the 5 most recent trades
    const recentTrades = trades.slice(0, 5);
    
    // Clear existing rows
    tradesTableBody.innerHTML = '';
    
    // Add new rows
    recentTrades.forEach(trade => {
        const row = document.createElement('tr');
        
        // Format time
        const tradeTime = new Date(trade.timestamp);
        const timeString = tradeTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        
        row.innerHTML = `
            <td>${timeString}</td>
            <td>${trade.symbol}</td>
            <td><span class="badge ${trade.side === 'buy' ? 'bg-success' : 'bg-danger'}">${trade.side.toUpperCase()}</span></td>
            <td>${formatCurrency(trade.price)}</td>
            <td>${trade.amount.toFixed(4)}</td>
        `;
        
        tradesTableBody.appendChild(row);
    });
}

// Update open positions count
function updateOpenPositions(trades) {
    const openPositionsElement = document.getElementById('open-positions');
    
    if (!openPositionsElement) return;
    
    // Count unique symbols with open positions
    const symbols = new Set();
    const openPositions = trades.filter(trade => {
        if (trade.side === 'buy' && !symbols.has(trade.symbol)) {
            symbols.add(trade.symbol);
            return true;
        }
        return false;
    });
    
    openPositionsElement.textContent = symbols.size;
}

// Update recent predictions table
function updateRecentPredictions(predictions) {
    const predictionsTableBody = document.getElementById('recent-predictions');
    
    if (!predictionsTableBody) return;
    
    // Sort predictions by timestamp (newest first)
    predictions.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    // Take only the 5 most recent predictions
    const recentPredictions = predictions.slice(0, 5);
    
    // Clear existing rows
    predictionsTableBody.innerHTML = '';
    
    // Add new rows
    recentPredictions.forEach(prediction => {
        const row = document.createElement('tr');
        
        // Format time
        const predTime = new Date(prediction.timestamp);
        const timeString = predTime.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        
        // Format signal
        const signalClass = prediction.signal === 1 ? 'bg-success' : 'bg-secondary';
        const signalText = prediction.signal === 1 ? 'BUY' : 'NONE';
        
        // Format models used
        const modelsUsed = Object.entries(prediction.model_predictions)
            .map(([name, pred]) => {
                return `${name.substring(0, 3).toUpperCase()}: ${pred === 1 ? '✓' : '✗'}`;
            })
            .join(', ');
        
        row.innerHTML = `
            <td>${timeString}</td>
            <td><span class="badge ${signalClass}">${signalText}</span></td>
            <td>${(prediction.confidence * 100).toFixed(1)}%</td>
            <td>${prediction.models_used}</td>
            <td><button class="btn btn-sm btn-outline-info">Details</button></td>
        `;
        
        predictionsTableBody.appendChild(row);
    });
    
    // Update model accuracy
    updateModelAccuracy(predictions);
}

// Update model accuracy display
function updateModelAccuracy(predictions) {
    const modelAccuracyElement = document.getElementById('model-accuracy');
    
    if (!modelAccuracyElement || !predictions.length) return;
    
    // Calculate average confidence
    const totalConfidence = predictions.reduce((sum, pred) => sum + pred.confidence, 0);
    const avgConfidence = totalConfidence / predictions.length;
    
    modelAccuracyElement.textContent = `${(avgConfidence * 100).toFixed(1)}%`;
}

// Update model performance chart
function updateModelPerformance(modelPerformance) {
    const ctx = document.getElementById('model-performance-chart');
    
    if (!ctx) return;
    
    // Prepare data for chart
    const datasets = [];
    const modelNames = Object.keys(modelPerformance);
    let labels = [];
    
    // Color mapping for models
    const colorMap = {
        'transformer': {
            borderColor: 'rgba(54, 162, 235, 1)',
            backgroundColor: 'rgba(54, 162, 235, 0.2)'
        },
        'lstm': {
            borderColor: 'rgba(255, 99, 132, 1)',
            backgroundColor: 'rgba(255, 99, 132, 0.2)'
        },
        'random_forest': {
            borderColor: 'rgba(75, 192, 192, 1)',
            backgroundColor: 'rgba(75, 192, 192, 0.2)'
        },
        'xgboost': {
            borderColor: 'rgba(255, 159, 64, 1)',
            backgroundColor: 'rgba(255, 159, 64, 0.2)'
        }
    };
    
    modelNames.forEach(modelName => {
        const model = modelPerformance[modelName];
        
        if (model.accuracy_history && model.accuracy_history.length > 0) {
            // Get labels from the first model (assuming all models have the same timestamps)
            if (labels.length === 0) {
                labels = model.accuracy_history.map(item => item.timestamp);
            }
            
            // Create dataset for this model
            const color = colorMap[modelName] || {
                borderColor: `rgba(${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, 1)`,
                backgroundColor: `rgba(${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, ${Math.floor(Math.random() * 255)}, 0.2)`
            };
            
            datasets.push({
                label: `${modelName.charAt(0).toUpperCase() + modelName.slice(1)} (${(model.current_weight * 100).toFixed(0)}%)`,
                data: model.accuracy_history.map(item => item.accuracy * 100),
                borderColor: color.borderColor,
                backgroundColor: color.backgroundColor,
                borderWidth: 2,
                tension: 0.1,
                fill: false
            });
        }
    });
    
    if (modelPerformanceChart) {
        modelPerformanceChart.data.labels = labels;
        modelPerformanceChart.data.datasets = datasets;
        modelPerformanceChart.update();
    } else {
        modelPerformanceChart = new Chart(ctx, {
            type: 'line',
            data: {
                labels: labels,
                datasets: datasets
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'top'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Accuracy: ${context.raw.toFixed(1)}%`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        grid: {
                            display: false
                        }
                    },
                    y: {
                        min: 0,
                        max: 100,
                        ticks: {
                            callback: function(value) {
                                return `${value}%`;
                            }
                        }
                    }
                }
            }
        });
    }
}

// Update system status display
function updateSystemStatusDisplay(data) {
    // Update status
    const statusElement = document.getElementById('system-status');
    if (statusElement) {
        statusElement.textContent = data.status.charAt(0).toUpperCase() + data.status.slice(1);
        statusElement.className = `card-text ${data.status === 'running' ? 'text-success' : 'text-warning'}`;
    }
    
    // Update models loaded
    const modelsElement = document.getElementById('models-loaded');
    if (modelsElement) {
        modelsElement.textContent = `${data.models_loaded} loaded (${data.active_models} active)`;
    }
    
    // Update prediction count
    const predictionCountElement = document.getElementById('prediction-count');
    if (predictionCountElement) {
        predictionCountElement.textContent = data.prediction_count.toLocaleString();
    }
    
    // Update device info
    const deviceElement = document.getElementById('device-info');
    if (deviceElement) {
        deviceElement.textContent = data.gpu_enabled ? `GPU (${data.device})` : 'CPU';
        deviceElement.className = `card-text ${data.gpu_enabled ? 'text-success' : ''}`;
    }
}

// Update system connection status
function updateSystemStatus(status) {
    const statusElement = document.getElementById('system-status');
    if (statusElement) {
        if (status === 'connected') {
            statusElement.textContent = 'Connected';
            statusElement.className = 'card-text text-success';
        } else {
            statusElement.textContent = 'Disconnected';
            statusElement.className = 'card-text text-danger';
        }
    }
}

// Format currency
function formatCurrency(value) {
    return new Intl.NumberFormat('en-US', {
        style: 'currency',
        currency: 'USD'
    }).format(value);
}

// Format percentage
function formatPercentage(value) {
    return `${(value * 100).toFixed(2)}%`;
}

// Format date
function formatDate(dateString) {
    const date = new Date(dateString);
    return date.toLocaleDateString();
}

// Format time
function formatTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
}
