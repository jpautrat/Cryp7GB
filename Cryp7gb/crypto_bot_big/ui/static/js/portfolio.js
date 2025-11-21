// Portfolio Page JavaScript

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
    
    // Fetch initial data
    fetchPortfolioData();
    fetchTradesData();
    
    // Set up refresh intervals
    setInterval(fetchPortfolioData, 60000); // Every minute
    setInterval(fetchTradesData, 30000); // Every 30 seconds
    
    // Add event listener for refresh button
    const refreshButton = document.querySelector('.btn-outline-secondary');
    if (refreshButton) {
        refreshButton.addEventListener('click', function() {
            fetchPortfolioData();
            fetchTradesData();
        });
    }
});

// Chart objects
let portfolioChart = null;
let allocationChart = null;

// Fetch portfolio data
function fetchPortfolioData() {
    fetch('/api/portfolio')
        .then(response => response.json())
        .then(data => {
            updatePortfolioSummary(data);
            updatePortfolioChart(data.portfolio_value);
            updateHoldings();
            updateRiskMetrics();
        })
        .catch(error => console.error('Error fetching portfolio data:', error));
}

// Fetch trades data
function fetchTradesData() {
    fetch('/api/trades')
        .then(response => response.json())
        .then(data => {
            updateTradeHistory(data.trades);
        })
        .catch(error => console.error('Error fetching trades data:', error));
}

// Update portfolio summary
function updatePortfolioSummary(data) {
    // Update total value
    const totalValueElement = document.getElementById('total-value');
    const totalChangeElement = document.getElementById('total-change');
    
    if (totalValueElement && data.current_value) {
        totalValueElement.textContent = formatCurrency(data.current_value);
    }
    
    if (totalChangeElement && data.portfolio_value && data.portfolio_value.length >= 2) {
        const currentValue = data.portfolio_value[data.portfolio_value.length - 1].value;
        const previousValue = data.portfolio_value[data.portfolio_value.length - 2].value;
        const changePercent = ((currentValue - previousValue) / previousValue) * 100;
        
        const changeText = `${changePercent >= 0 ? '+' : ''}${changePercent.toFixed(2)}% (24h)`;
        totalChangeElement.textContent = changeText;
        totalChangeElement.className = `card-text ${changePercent >= 0 ? 'text-success' : 'text-danger'}`;
    }
    
    // Update profit/loss (mock data)
    const profitLossElement = document.getElementById('profit-loss');
    const profitPercentElement = document.getElementById('profit-percent');
    
    if (profitLossElement && profitPercentElement) {
        const initialInvestment = 10000; // Mock initial investment
        const currentValue = data.current_value || 0;
        const profitLoss = currentValue - initialInvestment;
        const profitPercent = (profitLoss / initialInvestment) * 100;
        
        profitLossElement.textContent = formatCurrency(profitLoss);
        profitLossElement.className = `card-text ${profitLoss >= 0 ? 'text-white' : 'text-danger'}`;
        
        profitPercentElement.textContent = `${profitPercent >= 0 ? '+' : ''}${profitPercent.toFixed(2)}%`;
        profitPercentElement.className = `card-text ${profitPercent >= 0 ? 'text-white' : 'text-danger'}`;
    }
    
    // Update asset count (mock data)
    const assetCountElement = document.getElementById('asset-count');
    
    if (assetCountElement) {
        assetCountElement.textContent = '4'; // Mock asset count
    }
    
    // Update cash balance (mock data)
    const cashBalanceElement = document.getElementById('cash-balance');
    const cashPercentElement = document.getElementById('cash-percent');
    
    if (cashBalanceElement && cashPercentElement) {
        const cashBalance = 2500; // Mock cash balance
        const totalValue = data.current_value || 10000;
        const cashPercent = (cashBalance / totalValue) * 100;
        
        cashBalanceElement.textContent = formatCurrency(cashBalance);
        cashPercentElement.textContent = `${cashPercent.toFixed(2)}% of portfolio`;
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
    
    // Update allocation chart (mock data)
    updateAllocationChart();
}

// Update allocation chart
function updateAllocationChart() {
    const ctx = document.getElementById('allocation-chart');
    
    if (!ctx) return;
    
    // Mock allocation data
    const allocationData = {
        'BTC': 45,
        'ETH': 30,
        'XRP': 15,
        'LTC': 5,
        'Cash': 5
    };
    
    const labels = Object.keys(allocationData);
    const values = Object.values(allocationData);
    
    // Color mapping
    const colors = [
        'rgba(255, 99, 132, 0.8)',
        'rgba(54, 162, 235, 0.8)',
        'rgba(255, 206, 86, 0.8)',
        'rgba(75, 192, 192, 0.8)',
        'rgba(153, 102, 255, 0.8)',
        'rgba(255, 159, 64, 0.8)'
    ];
    
    if (allocationChart) {
        allocationChart.data.labels = labels;
        allocationChart.data.datasets[0].data = values;
        allocationChart.update();
    } else {
        allocationChart = new Chart(ctx, {
            type: 'doughnut',
            data: {
                labels: labels,
                datasets: [{
                    data: values,
                    backgroundColor: colors,
                    borderWidth: 1
                }]
            },
            options: {
                responsive: true,
                maintainAspectRatio: false,
                plugins: {
                    legend: {
                        display: true,
                        position: 'right'
                    },
                    tooltip: {
                        callbacks: {
                            label: function(context) {
                                return `${context.label}: ${context.raw}%`;
                            }
                        }
                    }
                }
            }
        });
    }
}

// Update holdings table
function updateHoldings() {
    const holdingsTableBody = document.getElementById('holdings-table');
    
    if (!holdingsTableBody) return;
    
    // Mock holdings data
    const holdings = [
        {
            asset: 'BTC',
            amount: 0.5,
            price: 30000,
            value: 15000,
            allocation: 45,
            profitLoss: 2000,
            profitLossPercent: 15.38
        },
        {
            asset: 'ETH',
            amount: 5,
            price: 2000,
            value: 10000,
            allocation: 30,
            profitLoss: 1000,
            profitLossPercent: 11.11
        },
        {
            asset: 'XRP',
            amount: 5000,
            price: 1,
            value: 5000,
            allocation: 15,
            profitLoss: -500,
            profitLossPercent: -9.09
        },
        {
            asset: 'LTC',
            amount: 10,
            price: 150,
            value: 1500,
            allocation: 5,
            profitLoss: 200,
            profitLossPercent: 15.38
        },
        {
            asset: 'Cash',
            amount: 1500,
            price: 1,
            value: 1500,
            allocation: 5,
            profitLoss: 0,
            profitLossPercent: 0
        }
    ];
    
    // Clear existing rows
    holdingsTableBody.innerHTML = '';
    
    // Add new rows
    holdings.forEach(holding => {
        const row = document.createElement('tr');
        
        // Format profit/loss
        const profitLossClass = holding.profitLoss >= 0 ? 'text-success' : 'text-danger';
        const profitLossPrefix = holding.profitLoss >= 0 ? '+' : '';
        
        row.innerHTML = `
            <td>${holding.asset}</td>
            <td>${holding.amount.toLocaleString(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 8 })}</td>
            <td>${formatCurrency(holding.price)}</td>
            <td>${formatCurrency(holding.value)}</td>
            <td>${holding.allocation.toFixed(1)}%</td>
            <td class="${profitLossClass}">${profitLossPrefix}${formatCurrency(holding.profitLoss)} (${profitLossPrefix}${holding.profitLossPercent.toFixed(2)}%)</td>
            <td>
                <button class="btn btn-sm btn-outline-primary">Buy</button>
                <button class="btn btn-sm btn-outline-danger">Sell</button>
            </td>
        `;
        
        holdingsTableBody.appendChild(row);
    });
}

// Update risk metrics
function updateRiskMetrics() {
    // Mock risk metrics
    const maxDrawdown = document.getElementById('max-drawdown');
    const sharpeRatio = document.getElementById('sharpe-ratio');
    const var95 = document.getElementById('var');
    const volatility = document.getElementById('volatility');
    
    if (maxDrawdown) maxDrawdown.textContent = '12.5%';
    if (sharpeRatio) sharpeRatio.textContent = '1.8';
    if (var95) var95.textContent = '$1,250';
    if (volatility) volatility.textContent = '15.2%';
}

// Update trade history
function updateTradeHistory(trades) {
    const tradeHistoryBody = document.getElementById('trade-history');
    
    if (!tradeHistoryBody) return;
    
    // Sort trades by timestamp (newest first)
    trades.sort((a, b) => new Date(b.timestamp) - new Date(a.timestamp));
    
    // Take only the 10 most recent trades
    const recentTrades = trades.slice(0, 10);
    
    // Clear existing rows
    tradeHistoryBody.innerHTML = '';
    
    // Add new rows
    recentTrades.forEach(trade => {
        const row = document.createElement('tr');
        
        // Format date
        const tradeDate = new Date(trade.timestamp);
        const dateString = tradeDate.toLocaleDateString();
        const timeString = tradeDate.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
        
        row.innerHTML = `
            <td>${dateString} ${timeString}</td>
            <td>${trade.symbol}</td>
            <td><span class="badge ${trade.side === 'buy' ? 'bg-success' : 'bg-danger'}">${trade.side.toUpperCase()}</span></td>
            <td>${trade.amount.toFixed(4)}</td>
            <td>${formatCurrency(trade.price)}</td>
            <td>${formatCurrency(trade.value)}</td>
            <td>${formatCurrency(trade.fee)}</td>
        `;
        
        tradeHistoryBody.appendChild(row);
    });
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
