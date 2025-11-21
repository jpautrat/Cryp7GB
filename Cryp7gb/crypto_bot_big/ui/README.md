# Cryptocurrency Trading Dashboard

This directory contains the web-based dashboard for the cryptocurrency trading system. The dashboard provides real-time monitoring of trading performance, portfolio management, and model analytics.

## Features

- **Real-time Dashboard**: Monitor portfolio value, open positions, model accuracy, and risk levels
- **Portfolio Management**: Track asset allocation, holdings, trade history, and performance metrics
- **Model Analytics**: Analyze model performance, accuracy, and feature importance
- **Trade History**: View recent trades and their outcomes
- **System Status**: Monitor the health and performance of the trading system

## Technology Stack

- **Backend**: Flask (Python)
- **Frontend**: HTML, CSS, JavaScript
- **Charts**: Chart.js
- **Real-time Updates**: Socket.IO
- **Styling**: Bootstrap 5

## Directory Structure

```
ui/
├── app.py                 # Flask application
├── static/                # Static assets
│   ├── css/               # CSS stylesheets
│   │   └── dashboard.css  # Dashboard styles
│   └── js/                # JavaScript files
│       ├── dashboard.js   # Main dashboard script
│       ├── models.js      # Models page script
│       └── portfolio.js   # Portfolio page script
└── templates/             # HTML templates
    ├── index.html         # Main dashboard template
    ├── models.html        # Models page template
    └── portfolio.html     # Portfolio page template
```

## Setup and Running

1. Install the required dependencies:
   ```bash
   pip install flask flask-socketio
   ```

2. Run the Flask application:
   ```bash
   python ui/app.py
   ```

3. Open your browser and navigate to:
   ```
   http://localhost:5000
   ```

## Integration with Trading System

The dashboard integrates with the trading system through the following mechanisms:

1. **Model Manager**: Fetches model performance metrics and predictions
2. **Risk Manager**: Retrieves risk metrics and portfolio constraints
3. **Socket.IO**: Provides real-time updates for model performance and trading activity

## Development

To extend the dashboard:

1. Add new routes in `app.py`
2. Create corresponding HTML templates in the `templates` directory
3. Add JavaScript functionality in the `static/js` directory
4. Update CSS styles in `static/css/dashboard.css`

## Screenshots

(Screenshots will be added once the dashboard is deployed)

## Future Enhancements

- User authentication and multi-user support
- Mobile-responsive design improvements
- Dark mode toggle
- Advanced charting with technical indicators
- Model training and tuning interface
- Backtesting visualization
- Alert and notification system
