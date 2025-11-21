// Models Page JavaScript

// Initialize charts and data when the DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    // Initialize Socket.IO
    const socket = io();
    
    // Socket.IO event handlers
    socket.on('connect', function() {
        console.log('Connected to server');
    });
    
    socket.on('disconnect', function() {
        console.log('Disconnected from server');
    });
    
    socket.on('model_update', function(data) {
        console.log('Received model update:', data);
        updateModelPerformance(data);
        updateModelList(data);
    });
    
    // Fetch initial data
    fetchModelsData();
    fetchSystemStatus();
    
    // Set up refresh intervals
    setInterval(fetchModelsData, 30000); // Every 30 seconds
    setInterval(fetchSystemStatus, 30000); // Every 30 seconds
    
    // Add event listener for refresh button
    const refreshButton = document.querySelector('.btn-outline-secondary');
    if (refreshButton) {
        refreshButton.addEventListener('click', function() {
            fetchModelsData();
            fetchSystemStatus();
        });
    }
});

// Chart objects
let modelHistoryChart = null;
let featureImportanceChart = null;

// Fetch models data
function fetchModelsData() {
    fetch('/api/models')
        .then(response => response.json())
        .then(data => {
            updateModelPerformance(data.model_performance);
            updateModelList(data.model_performance);
            updateModelHistoryChart(data.model_performance);
        })
        .catch(error => console.error('Error fetching models data:', error));
}

// Fetch system status
function fetchSystemStatus() {
    fetch('/api/system_status')
        .then(response => response.json())
        .then(data => {
            updateSystemStatus(data);
        })
        .catch(error => console.error('Error fetching system status:', error));
}

// Update model performance overview
function updateModelPerformance(modelPerformance) {
    // Update active models count
    const activeModelsElement = document.getElementById('active-models-count');
    const totalModelsElement = document.getElementById('total-models-count');
    
    if (activeModelsElement && totalModelsElement) {
        const modelNames = Object.keys(modelPerformance);
        const activeModels = modelNames.filter(name => 
            modelPerformance[name].current_weight > 0
        );
        
        activeModelsElement.textContent = activeModels.length;
        totalModelsElement.textContent = modelNames.length;
    }
    
    // Update best model
    const bestModelNameElement = document.getElementById('best-model-name');
    const bestModelAccuracyElement = document.getElementById('best-model-accuracy');
    
    if (bestModelNameElement && bestModelAccuracyElement) {
        let bestModel = null;
        let bestAccuracy = 0;
        
        Object.entries(modelPerformance).forEach(([name, model]) => {
            if (model.current_accuracy > bestAccuracy) {
                bestAccuracy = model.current_accuracy;
                bestModel = name;
            }
        });
        
        if (bestModel) {
            bestModelNameElement.textContent = bestModel.charAt(0).toUpperCase() + bestModel.slice(1);
            bestModelAccuracyElement.textContent = `${(bestAccuracy * 100).toFixed(1)}%`;
        }
    }
    
    // Update ensemble accuracy
    const ensembleAccuracyElement = document.getElementById('ensemble-accuracy');
    
    if (ensembleAccuracyElement) {
        // Calculate weighted average accuracy
        let totalWeight = 0;
        let weightedAccuracy = 0;
        
        Object.entries(modelPerformance).forEach(([name, model]) => {
            const weight = model.current_weight || 0;
            const accuracy = model.current_accuracy || 0;
            
            weightedAccuracy += weight * accuracy;
            totalWeight += weight;
        });
        
        const ensembleAccuracy = totalWeight > 0 ? weightedAccuracy / totalWeight : 0;
        ensembleAccuracyElement.textContent = `${(ensembleAccuracy * 100).toFixed(1)}%`;
    }
}

// Update model list table
function updateModelList(modelPerformance) {
    const modelListElement = document.getElementById('model-list');
    
    if (!modelListElement) return;
    
    // Clear existing rows
    modelListElement.innerHTML = '';
    
    // Add new rows
    Object.entries(modelPerformance).forEach(([name, model]) => {
        const row = document.createElement('tr');
        
        // Format model name
        const formattedName = name.charAt(0).toUpperCase() + name.slice(1);
        
        // Determine model type
        let modelType = 'Unknown';
        if (name.includes('transformer')) {
            modelType = 'Transformer';
        } else if (name.includes('lstm')) {
            modelType = 'LSTM';
        } else if (name.includes('forest')) {
            modelType = 'Random Forest';
        } else if (name.includes('xgboost')) {
            modelType = 'XGBoost';
        }
        
        // Format status
        const isActive = model.current_weight > 0;
        const statusClass = isActive ? 'bg-success' : 'bg-secondary';
        const statusText = isActive ? 'Active' : 'Inactive';
        
        // Format last updated
        const lastUpdated = model.accuracy_history && model.accuracy_history.length > 0
            ? new Date(model.accuracy_history[model.accuracy_history.length - 1].timestamp).toLocaleString()
            : 'Unknown';
        
        row.innerHTML = `
            <td>${formattedName}</td>
            <td>${modelType}</td>
            <td><span class="badge ${statusClass}">${statusText}</span></td>
            <td>${(model.current_accuracy * 100).toFixed(1)}%</td>
            <td>${(model.current_weight * 100).toFixed(1)}%</td>
            <td>${lastUpdated}</td>
            <td>
                <button class="btn btn-sm btn-outline-primary view-model" data-model="${name}">View</button>
                <button class="btn btn-sm btn-outline-secondary edit-model" data-model="${name}">Edit</button>
                <button class="btn btn-sm btn-outline-danger delete-model" data-model="${name}">Delete</button>
            </td>
        `;
        
        modelListElement.appendChild(row);
    });
    
    // Add event listeners for model actions
    document.querySelectorAll('.view-model').forEach(button => {
        button.addEventListener('click', function() {
            const modelName = this.getAttribute('data-model');
            viewModelDetails(modelName, modelPerformance[modelName]);
        });
    });
    
    document.querySelectorAll('.edit-model').forEach(button => {
        button.addEventListener('click', function() {
            const modelName = this.getAttribute('data-model');
            editModel(modelName, modelPerformance[modelName]);
        });
    });
    
    document.querySelectorAll('.delete-model').forEach(button => {
        button.addEventListener('click', function() {
            const modelName = this.getAttribute('data-model');
            deleteModel(modelName);
        });
    });
}

// Update model history chart
function updateModelHistoryChart(modelPerformance) {
    const ctx = document.getElementById('model-history-chart');
    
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
    
    if (modelHistoryChart) {
        modelHistoryChart.data.labels = labels;
        modelHistoryChart.data.datasets = datasets;
        modelHistoryChart.update();
    } else {
        modelHistoryChart = new Chart(ctx, {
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

// Update feature importance chart
function updateFeatureImportanceChart(features) {
    const ctx = document.getElementById('feature-importance-chart');
    
    if (!ctx) return;
    
    // Sample feature importance data
    const featureData = features || {
        'price': 0.25,
        'volume': 0.18,
        'rsi': 0.15,
        'macd': 0.12,
        'bollinger': 0.10,
        'ema': 0.08,
        'atr': 0.07,
        'obv': 0.05
    };
    
    // Sort features by importance
    const sortedFeatures = Object.entries(featureData)
        .sort((a, b) => b[1] - a[1])
        .reduce((obj, [key, value]) => {
            obj[key] = value;
            return obj;
        }, {});
    
    if (featureImportanceChart) {
        featureImportanceChart.data.labels = Object.keys(sortedFeatures);
        featureImportanceChart.data.datasets[0].data = Object.values(sortedFeatures);
        featureImportanceChart.update();
    } else {
        featureImportanceChart = new Chart(ctx, {
            type: 'bar',
            data: {
                labels: Object.keys(sortedFeatures),
                datasets: [{
                    label: 'Feature Importance',
                    data: Object.values(sortedFeatures),
                    backgroundColor: 'rgba(75, 192, 192, 0.6)',
                    borderColor: 'rgba(75, 192, 192, 1)',
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                indexAxis: 'y',
                plugins: {
                    legend: {
                        display: false
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `Importance: ${(context.raw * 100).toFixed(1)}%`;
                            }
                        }
                    }
                },
                scales: {
                    x: {
                        beginAtZero: true,
                        max: Math.max(...Object.values(sortedFeatures)) * 1.1,
                        ticks: {
                            callback: function(value) {
                                return `${(value * 100).toFixed(0)}%`;
                            }
                        }
                    }
                }
            }
        });
    }
}

// Update system status
function updateSystemStatus(data) {
    // Update prediction time
    const predictionTimeElement = document.getElementById('avg-prediction-time');
    if (predictionTimeElement) {
        predictionTimeElement.textContent = `${data.avg_prediction_time.toFixed(2)} ms`;
    }
}

// View model details
function viewModelDetails(modelName, modelData) {
    console.log(`Viewing model: ${modelName}`, modelData);
    
    // Update model architecture section
    const architectureElement = document.getElementById('model-architecture');
    if (architectureElement) {
        let architectureHTML = '';
        
        if (modelName.includes('transformer')) {
            architectureHTML = `
                <h5>Transformer Model</h5>
                <p>A sequence-to-sequence model based on the Transformer architecture.</p>
                <ul>
                    <li><strong>Input Features:</strong> 9</li>
                    <li><strong>Sequence Length:</strong> 60</li>
                    <li><strong>Embedding Dimension:</strong> 64</li>
                    <li><strong>Number of Heads:</strong> 4</li>
                    <li><strong>Number of Layers:</strong> 2</li>
                    <li><strong>Dropout:</strong> 0.1</li>
                </ul>
            `;
        } else if (modelName.includes('lstm')) {
            architectureHTML = `
                <h5>LSTM Model</h5>
                <p>A recurrent neural network using Long Short-Term Memory cells.</p>
                <ul>
                    <li><strong>Input Features:</strong> 9</li>
                    <li><strong>Sequence Length:</strong> 60</li>
                    <li><strong>Hidden Size:</strong> 64</li>
                    <li><strong>Number of Layers:</strong> 2</li>
                    <li><strong>Dropout:</strong> 0.2</li>
                </ul>
            `;
        } else if (modelName.includes('forest')) {
            architectureHTML = `
                <h5>Random Forest Model</h5>
                <p>An ensemble of decision trees for regression.</p>
                <ul>
                    <li><strong>Input Features:</strong> 9</li>
                    <li><strong>Number of Trees:</strong> 100</li>
                    <li><strong>Max Depth:</strong> 10</li>
                    <li><strong>Min Samples Split:</strong> 2</li>
                    <li><strong>Min Samples Leaf:</strong> 1</li>
                </ul>
            `;
        } else if (modelName.includes('xgboost')) {
            architectureHTML = `
                <h5>XGBoost Model</h5>
                <p>A gradient boosting model for regression.</p>
                <ul>
                    <li><strong>Input Features:</strong> 9</li>
                    <li><strong>Number of Trees:</strong> 100</li>
                    <li><strong>Max Depth:</strong> 6</li>
                    <li><strong>Learning Rate:</strong> 0.1</li>
                    <li><strong>Subsample:</strong> 0.8</li>
                </ul>
            `;
        } else {
            architectureHTML = `
                <h5>${modelName.charAt(0).toUpperCase() + modelName.slice(1)} Model</h5>
                <p>No detailed architecture information available.</p>
            `;
        }
        
        architectureElement.innerHTML = architectureHTML;
    }
    
    // Update feature importance chart
    let featureImportance = null;
    
    if (modelName.includes('transformer')) {
        featureImportance = {
            'price': 0.22,
            'volume': 0.18,
            'rsi': 0.16,
            'macd': 0.14,
            'bollinger': 0.12,
            'ema': 0.08,
            'atr': 0.06,
            'obv': 0.04
        };
    } else if (modelName.includes('lstm')) {
        featureImportance = {
            'price': 0.25,
            'volume': 0.20,
            'rsi': 0.15,
            'macd': 0.12,
            'bollinger': 0.10,
            'ema': 0.08,
            'atr': 0.06,
            'obv': 0.04
        };
    } else if (modelName.includes('forest')) {
        featureImportance = {
            'price': 0.30,
            'volume': 0.15,
            'rsi': 0.12,
            'macd': 0.10,
            'bollinger': 0.10,
            'ema': 0.09,
            'atr': 0.08,
            'obv': 0.06
        };
    } else if (modelName.includes('xgboost')) {
        featureImportance = {
            'price': 0.28,
            'volume': 0.16,
            'rsi': 0.14,
            'macd': 0.12,
            'bollinger': 0.10,
            'ema': 0.08,
            'atr': 0.07,
            'obv': 0.05
        };
    }
    
    updateFeatureImportanceChart(featureImportance);
}

// Edit model
function editModel(modelName, modelData) {
    console.log(`Editing model: ${modelName}`, modelData);
    alert(`Editing model ${modelName} is not implemented yet.`);
}

// Delete model
function deleteModel(modelName) {
    console.log(`Deleting model: ${modelName}`);
    if (confirm(`Are you sure you want to delete the model "${modelName}"?`)) {
        alert(`Deleting model ${modelName} is not implemented yet.`);
    }
}
