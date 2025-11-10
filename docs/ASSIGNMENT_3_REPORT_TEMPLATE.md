# Assignment 3 Report Generation Guide

> **Purpose**: This document provides a complete template and data collection guide for generating the Assignment 3 PDF report. Follow this structure and formatting instructions to create a professional 3-5 page report.

---

## Report Structure Overview

The report should contain **4 main sections**:
1. Adaptive/Continuous Learning Mechanism (1-1.5 pages)
2. Evaluation and Monitoring Approach (1-1.5 pages)
3. Portfolio Management Strategy and Performance Visualization (1-1.5 pages)
4. Screenshots and Sample Runs (0.5-1 page)

**Total Length**: 3-5 pages (excluding title page and references if needed)

---

## Formatting Specifications

### General Document Settings
- **Page Size**: A4 (210mm × 297mm)
- **Margins**: 
  - Top: 2.5cm (1 inch)
  - Bottom: 2.5cm (1 inch)
  - Left: 3cm (1.2 inches)
  - Right: 2.5cm (1 inch)
- **Line Spacing**: 1.15 (or 1.5 for better readability)
- **Paragraph Spacing**: 6pt after paragraphs
- **Page Numbers**: Bottom center, starting from page 2 (if title page exists)

### Font Specifications

| Element | Font Family | Font Size | Style | Alignment |
|--------|-------------|-----------|-------|-----------|
| **Title Page Title** | Arial or Calibri | 18pt | Bold | Center |
| **Title Page Subtitle** | Arial or Calibri | 14pt | Regular | Center |
| **Title Page Author/Date** | Arial or Calibri | 12pt | Regular | Center |
| **Main Heading (H1)** | Arial or Calibri | 16pt | Bold | Left |
| **Subheading (H2)** | Arial or Calibri | 14pt | Bold | Left |
| **Sub-subheading (H3)** | Arial or Calibri | 12pt | Bold | Left |
| **Body Text** | Arial or Calibri | 11pt | Regular | Justified |
| **Figure Captions** | Arial or Calibri | 10pt | Italic | Center |
| **Table Captions** | Arial or Calibri | 10pt | Bold | Left |
| **Code/Technical Terms** | Courier New | 10pt | Regular | Left |
| **Bullet Points** | Arial or Calibri | 11pt | Regular | Left |

### Color Scheme
- **Text Color**: Black (#000000)
- **Headings**: Dark Blue (#1E3A8A) or Black
- **Hyperlinks**: Blue (#0066CC)
- **Code Blocks Background**: Light Gray (#F5F5F5)
- **Table Headers**: Light Gray (#E5E7EB)

### Tables
- **Border**: 1pt solid black for outer border
- **Inner borders**: 0.5pt solid gray
- **Header row**: Bold, background color #E5E7EB
- **Alternating rows**: White and #F9FAFB
- **Cell padding**: 6pt vertical, 8pt horizontal

### Figures/Screenshots
- **Border**: 1pt solid black (optional)
- **Resolution**: Minimum 300 DPI for print quality
- **Caption placement**: Below figure, centered
- **Caption format**: "Figure X: [Description]"
- **Maximum width**: 16cm (to fit within margins)

---

## Section 1: Adaptive/Continuous Learning Mechanism

### Section Heading Format
**Heading**: "1. Adaptive and Continuous Learning Mechanism" (16pt, Bold, Left-aligned)

### Subsection Structure

#### 1.1 Overview (Subheading: 14pt, Bold)
**Content to Include**:
- Brief introduction (2-3 sentences) explaining why adaptive learning is critical for financial forecasting
- Statement that the system implements multiple adaptive mechanisms

**Sample Opening**:
> "Financial markets exhibit non-stationary behavior, requiring forecasting models to adapt continuously to changing market conditions. This system implements a comprehensive adaptive learning framework that combines rolling-window retraining, incremental updates, and dynamic ensemble weighting to maintain prediction accuracy over time."

#### 1.2 Rolling Window Retraining (Subheading: 14pt, Bold)
**Content to Include**:
- Description of `RollingWindowTrainer` class
- How it selects data windows (default 90 days)
- When retraining is triggered (scheduler-based and manual)
- Model version tracking

**Data to Collect**:
```powershell
# Command to show retraining evidence
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.model_versions.find({retraining_method:"scheduled"}, {_id:0, model_type:1, version_id:1, training_date:1, window_days:1}).sort({training_date:-1}).limit(5)'
```

**Expected Output Format**:
- Table showing model versions with retraining metadata
- Explanation of how versions are tracked and activated

**Text to Include**:
- "The system employs a rolling-window retraining strategy where models are periodically retrained on the most recent N days of data (default: 90 days). This ensures models adapt to recent market trends while maintaining sufficient historical context."
- "Each retraining operation creates a new model version with a unique version ID, stored in the `model_versions` collection. The system automatically activates the latest version, ensuring forecasts use the most up-to-date models."

#### 1.3 Incremental Updates (Subheading: 14pt, Bold)
**Content to Include**:
- Description of `IncrementalUpdater` class
- Three types of incremental updates:
  - Moving Average: Appends new data to history
  - ARIMA: Re-fits on extended dataset
  - GRU: Fine-tuning with reduced learning rate
- Benefits over full retraining

**Data to Collect**:
```powershell
# Example showing incremental update
docker compose exec backend python -c "import numpy as np; from backend.models.moving_average import MovingAverageModel; from backend.models.adaptive_learning import IncrementalUpdater; model = MovingAverageModel(window=5); model.fit(np.arange(10)); print('Before update:', model.history[-5:]); IncrementalUpdater.update_moving_average(model, np.array([100,101])); print('After update:', model.history[-5:])"
```

**Text to Include**:
- "For scenarios requiring rapid adaptation without full retraining, the system provides incremental update mechanisms. Moving Average models can append new data points to their history, ARIMA models can be re-fitted on extended datasets, and GRU models support fine-tuning with a reduced learning rate to incorporate new patterns without losing previously learned features."

#### 1.4 Adaptive Ensemble Weighting (Subheading: 14pt, Bold)
**Content to Include**:
- Description of `AdaptiveEnsemble` class
- How weights are calculated based on recent performance
- Exponential decay mechanism
- How evaluation metrics influence weights

**Data to Collect**:
```powershell
# Show ensemble weights from recent forecasts
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.btc_forecasts.find({ensemble_weights: {$exists:true, $ne:null}}, {_id:0, timestamp:1, ensemble_weights:1}).sort({timestamp:-1}).limit(3)'
```

**Expected Output Format**:
- Table showing timestamp and ensemble weights for each model type
- Explanation of weight distribution

**Text to Include**:
- "The adaptive ensemble dynamically adjusts model weights based on recent evaluation metrics (RMSE, MAE, MAPE). Models with lower recent errors receive higher weights, with an exponential decay mechanism ensuring recent performance has greater influence than historical performance."
- "This adaptive weighting allows the system to automatically favor the most accurate model for current market conditions, improving overall forecast quality."

#### 1.5 Model Version Management (Subheading: 14pt, Bold)
**Content to Include**:
- Description of `ModelManager` class
- How model checkpoints are stored
- Version activation mechanism
- Audit trail capabilities

**Data to Collect**:
```powershell
# Show model version metadata
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.model_versions.find({is_active:true}, {_id:0, model_type:1, version_id:1, training_date:1, performance_metrics:1}).sort({training_date:-1}).limit(3)'
```

**Text to Include**:
- "All model versions are tracked in the `model_versions` collection, storing metadata including training date, performance metrics, and activation status. This provides a complete audit trail, allowing reconstruction of which model version produced any given forecast."

---

## Section 2: Evaluation and Monitoring Approach

### Section Heading Format
**Heading**: "2. Evaluation and Monitoring Approach" (16pt, Bold, Left-aligned)

### Subsection Structure

#### 2.1 Continuous Evaluation Framework (Subheading: 14pt, Bold)
**Content to Include**:
- Description of `PredictionEvaluator` class
- Automatic evaluation when ground truth becomes available
- Manual evaluation triggers
- Metrics computed: RMSE, MAE, MAPE

**Data to Collect**:
```powershell
# Show evaluation metrics
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.evaluation_metrics.find({}, {_id:0, model_type:1, timestamp:1, rmse:1, mae:1, mape:1, num_evaluated_points:1}).sort({timestamp:-1}).limit(5)'
```

**Expected Output Format**:
- Table showing recent evaluation metrics
- Explanation of each metric

**Text to Include**:
- "The system implements continuous evaluation through the `PredictionEvaluator` class, which automatically matches predictions with ground truth data once actual prices become available. For each evaluated prediction, the system computes three key metrics: Root Mean Squared Error (RMSE), Mean Absolute Error (MAE), and Mean Absolute Percentage Error (MAPE)."
- "Evaluations are stored in the `evaluation_metrics` collection, creating a time series of model performance that feeds both the adaptive ensemble and monitoring dashboards."

#### 2.2 Monitoring Dashboard Architecture (Subheading: 14pt, Bold)
**Content to Include**:
- Description of monitoring API endpoints
- Three separate metrics charts (RMSE, MAE, MAPE)
- Real-time error tracking
- System health indicators

**Data to Collect**:
```powershell
# Get monitoring summary
Invoke-RestMethod -Method Get "http://localhost:5000/api/monitoring/summary"
```

**Expected Output Format**:
- JSON response showing system status
- Explanation of key indicators

**Text to Include**:
- "The monitoring system provides RESTful APIs (`/api/monitoring/metrics`, `/api/monitoring/recent-errors`, `/api/monitoring/summary`) that aggregate evaluation data into time series suitable for visualization."
- "The frontend monitoring dashboard displays three separate charts for RMSE, MAE, and MAPE metrics over time, allowing operators to identify performance trends and degradation patterns."
- "Recent errors are displayed in a tabular format, showing timestamp, model type, and error metrics for quick identification of problematic predictions."

#### 2.3 Error Overlay Visualization (Subheading: 14pt, Bold)
**Content to Include**:
- Description of candlestick chart with error overlays
- How RMSE, MAE, and MAPE are visualized as error bands
- Actual vs predicted price comparison
- Dynamic updates as new evaluations arrive

**Screenshot Placeholder**:
```
[SCREENSHOT_PLACEHOLDER_1]
Figure 1: Monitoring Dashboard - Candlestick Chart with Error Overlays
Location: Monitoring tab → Candlestick chart section
Content: Should show:
- Historical candlestick data (green/red candles)
- Ensemble forecast line (orange dashed)
- Actual price line for evaluated points (blue)
- RMSE error bands (red shaded region)
- MAE error bands (blue shaded region)
- MAPE error bands (green shaded region)
- Legend showing all elements
```

**Text to Include**:
- "The monitoring dashboard includes a specialized candlestick chart that overlays model predictions with error visualizations. For each evaluated prediction point, the chart displays the actual price (from historical data), the predicted price, and error bands calculated from RMSE, MAE, and MAPE metrics."
- "Error bands are rendered as semi-transparent shaded regions around predicted prices, with RMSE bands (red), MAE bands (blue), and MAPE bands (green) providing multiple perspectives on prediction uncertainty."
- "This visualization enables operators to quickly identify periods where model predictions deviate significantly from actual prices and assess the reliability of forecasts."

#### 2.4 Retrospective Evaluation (Subheading: 14pt, Bold)
**Content to Include**:
- Description of retrospective evaluation feature
- How it generates predictions for past dates
- Use case for populating monitoring dashboard
- API endpoint and execution

**Data to Collect**:
```powershell
# Trigger retrospective evaluation
Invoke-RestMethod -Method Post `
  -Uri http://localhost:5000/api/evaluation/retrospective `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"days":10, "use_gru":false}'
```

**Text to Include**:
- "The system supports retrospective evaluation, which generates predictions for historical dates and immediately evaluates them against known ground truth. This feature is particularly useful for populating the monitoring dashboard with evaluation data when the system is first deployed or when historical analysis is required."

---

## Section 3: Portfolio Management Strategy and Performance Visualization

### Section Heading Format
**Heading**: "3. Portfolio Management Strategy and Performance Visualization" (16pt, Bold, Left-aligned)

### Subsection Structure

#### 3.1 Portfolio Architecture (Subheading: 14pt, Bold)
**Content to Include**:
- Description of `Portfolio` class
- Cash and BTC holdings tracking
- Transaction history
- Integration with forecast predictions

**Data to Collect**:
```powershell
# Get portfolio status
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/status?portfolio_id=default"
```

**Expected Output Format**:
- JSON showing current portfolio state
- Explanation of fields

**Text to Include**:
- "The portfolio management system maintains a simulated trading portfolio that tracks cash (USD) and Bitcoin (BTC) holdings. Each portfolio is identified by a unique portfolio ID and stores its complete transaction history in MongoDB."
- "The portfolio integrates with forecast predictions, allowing trading strategies to make decisions based on model predictions. Current market prices are retrieved from the latest historical data in the database."

#### 3.2 Trading Strategies (Subheading: 14pt, Bold)
**Content to Include**:
- Description of available strategies:
  - Baseline Strategy
  - Momentum Strategy
  - Model Strategy
  - User-Defined Strategy
- How strategies use forecast data
- Decision logic for buy/sell/hold

**Data to Collect**:
```powershell
# Execute strategy decision
Invoke-RestMethod -Method Post `
  -Uri "http://localhost:5000/api/portfolio/strategy?portfolio_id=default" `
  -Headers @{"Content-Type"="application/json"} `
  -Body '{"strategy_type":"model","execute":false}'
```

**Text to Include**:
- "The system implements four trading strategies: Baseline (simple buy/sell rules), Momentum (trend-following), Model (forecast-based), and User-Defined (custom rules). Each strategy receives current portfolio state, market prices, and forecast predictions to make trading decisions."
- "The Model Strategy specifically leverages ensemble forecast predictions, comparing predicted prices with current prices to identify buying or selling opportunities."

#### 3.3 Performance Metrics (Subheading: 14pt, Bold)
**Content to Include**:
- Description of performance calculations:
  - Total Return
  - Volatility (rolling standard deviation)
  - Sharpe Ratio
- Portfolio value history
- Visualization in dashboard

**Data to Collect**:
```powershell
# Get performance metrics
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/performance?portfolio_id=default"
```

**Expected Output Format**:
- JSON showing returns, volatility, Sharpe ratio
- Portfolio value history array

**Text to Include**:
- "The portfolio system computes comprehensive performance metrics including total return (percentage change from initial value), volatility (rolling standard deviation of daily returns), and Sharpe ratio (risk-adjusted return measure)."
- "These metrics are calculated from the portfolio's transaction history and value snapshots, providing quantitative measures of trading strategy effectiveness."

#### 3.4 Portfolio Dashboard Visualization (Subheading: 14pt, Bold)
**Content to Include**:
- Description of portfolio dashboard components
- Real-time status cards
- Portfolio value chart over time
- Transaction history table

**Screenshot Placeholder**:
```
[SCREENSHOT_PLACEHOLDER_2]
Figure 2: Portfolio Dashboard - Performance Visualization
Location: Portfolio tab → Main dashboard view
Content: Should show:
- Status cards: Cash, BTC Holdings, Portfolio Value, BTC Price
- Performance metrics: Total Return, Volatility, Sharpe Ratio
- Portfolio Value Over Time chart (line chart showing value progression)
- Transaction History table (showing buy/sell transactions with timestamps)
```

**Text to Include**:
- "The portfolio dashboard provides real-time visualization of portfolio state through status cards displaying current cash, BTC holdings, total portfolio value, and current BTC price."
- "A line chart tracks portfolio value over time, allowing users to visualize portfolio growth and identify periods of gains or losses."
- "The transaction history table provides a complete audit trail of all buy and sell operations, including timestamps, amounts, prices, and transaction totals."

---

## Section 4: Screenshots and Sample Runs

### Section Heading Format
**Heading**: "4. Screenshots and Sample Runs" (16pt, Bold, Left-aligned)

### Subsection Structure

#### 4.1 Monitoring Dashboard - Metrics Charts (Subheading: 14pt, Bold)
**Screenshot Placeholder**:
```
[SCREENSHOT_PLACEHOLDER_3]
Figure 3: Monitoring Dashboard - Separate Metrics Charts
Location: Monitoring tab → Metrics charts section
Content: Should show:
- Three separate charts arranged vertically:
  - RMSE Chart (red line, showing RMSE values over time)
  - MAE Chart (blue line, showing MAE values over time)
  - MAPE Chart (green line, showing MAPE values over time)
- Each chart should have proper axis labels and date range
- Filter dropdowns visible (Model Type, Days Back)
```

**Text to Include**:
- "Figure 3 demonstrates the three separate metrics charts in the monitoring dashboard. Each chart displays a single metric (RMSE, MAE, or MAPE) over time, allowing for detailed analysis of individual metric trends without visual clutter from combining multiple scales."

#### 4.2 Monitoring Dashboard - Candlestick Chart with Error Overlays (Subheading: 14pt, Bold)
**Screenshot Placeholder**:
```
[SCREENSHOT_PLACEHOLDER_4]
Figure 4: Monitoring Dashboard - Candlestick Chart with Error Overlays
Location: Monitoring tab → Candlestick chart section
Content: Should show:
- Historical candlestick chart (green/red candles)
- Ensemble forecast line (orange dashed line)
- Actual price line for evaluated points (blue line)
- Error bands:
  - RMSE bands (red shaded region)
  - MAE bands (blue shaded region)
  - MAPE bands (green shaded region)
- Legend clearly showing all elements
- Chart title: "Bitcoin Price - Actual vs Predicted with Error Overlays"
- Refresh button visible
```

**Text to Include**:
- "Figure 4 illustrates the candlestick chart with error overlays in the monitoring section. This visualization combines historical price data (candlesticks), model predictions (orange line), actual prices for evaluated points (blue line), and error bands representing prediction uncertainty."
- "The error bands enable operators to assess prediction reliability at a glance, with wider bands indicating higher uncertainty and narrower bands indicating more confident predictions."

#### 4.3 Portfolio Dashboard - Growth Visualization (Subheading: 14pt, Bold)
**Screenshot Placeholder**:
```
[SCREENSHOT_PLACEHOLDER_5]
Figure 5: Portfolio Dashboard - Portfolio Value Growth
Location: Portfolio tab → Portfolio Value Over Time chart
Content: Should show:
- Line chart showing portfolio value progression over time
- X-axis: Date/Time
- Y-axis: Portfolio Value (USD)
- Clear upward or downward trend visible
- Multiple data points showing value changes
- Chart title: "Portfolio Value Over Time"
```

**Text to Include**:
- "Figure 5 displays the portfolio value growth chart, showing how the portfolio value changes over time based on trading activities and market price movements."
- "This visualization helps users understand the effectiveness of their trading strategies and identify periods of portfolio growth or decline."

#### 4.4 Sample API Responses (Subheading: 14pt, Bold)
**Content to Include**:
- Sample JSON responses from key endpoints
- Formatted code blocks showing API structure

**Data to Collect**:
```powershell
# Sample responses to include:
# 1. Forecast response
Invoke-RestMethod -Method Post -Uri http://localhost:5000/api/forecast -Headers @{"Content-Type"="application/json"} -Body '{"horizon":24}'

# 2. Evaluation response
Invoke-RestMethod -Method Post -Uri http://localhost:5000/api/evaluation/evaluate -Headers @{"Content-Type"="application/json"} -Body '{"days_back":7}'

# 3. Portfolio status response
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/status?portfolio_id=default"
```

**Text Format**:
- Include formatted JSON responses in code blocks
- Explain key fields in each response
- Show how responses feed the frontend visualizations

---

## Data Collection Checklist

Before generating the report, collect the following data:

### Command Outputs to Capture

- [ ] Model version metadata showing retraining
- [ ] Ensemble weights from recent forecasts
- [ ] Evaluation metrics (RMSE, MAE, MAPE) from database
- [ ] Monitoring summary API response
- [ ] Portfolio status and performance metrics
- [ ] Strategy decision examples
- [ ] Forecast API response structure

### Screenshots to Capture

- [ ] Monitoring dashboard - Three separate metrics charts (RMSE, MAE, MAPE)
- [ ] Monitoring dashboard - Candlestick chart with error overlays
- [ ] Portfolio dashboard - Status cards and performance metrics
- [ ] Portfolio dashboard - Portfolio value growth chart
- [ ] Portfolio dashboard - Transaction history table
- [ ] Forecast tab - Candlestick chart with forecast overlays (for comparison)

### Screenshot Capture Instructions

1. **Resolution**: Capture at 1920x1080 or higher, then resize to fit report width (max 16cm)
2. **Browser**: Use Chrome or Edge with developer tools closed
3. **Zoom**: Set browser zoom to 100%
4. **Data**: Ensure dashboard has meaningful data (run retrospective evaluation if needed)
5. **Annotations**: Add arrows or labels if needed to highlight specific features
6. **File Format**: Save as PNG or high-quality JPEG

---

## Report Generation Instructions for AI

When feeding this template to an AI for PDF generation:

1. **Use the structure exactly as provided** - maintain heading hierarchy
2. **Fill in data sections** with actual command outputs and API responses
3. **Replace screenshot placeholders** with actual images (or keep placeholders if generating template)
4. **Apply formatting specifications** strictly (fonts, sizes, spacing)
5. **Ensure tables are properly formatted** with borders and alternating rows
6. **Check page breaks** - avoid orphaned headings at page bottom
7. **Verify all figures have captions** below the image
8. **Ensure consistent terminology** throughout (e.g., always "RMSE" not "rmse")
9. **Add page numbers** starting from page 2
10. **Include a title page** with:
    - Report Title: "Assignment 3: Adaptive Bitcoin Forecasting System"
    - Subtitle: "Continuous Learning, Evaluation, and Portfolio Management"
    - Author Name
    - Date
    - Course Information (if applicable)

---

## Sample Data Collection Script

Create a PowerShell script to collect all required data:

```powershell
# assignment3_data_collection.ps1

Write-Host "Collecting Assignment 3 Report Data..." -ForegroundColor Green

# 1. Model Versions
Write-Host "`n1. Model Versions:" -ForegroundColor Yellow
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.model_versions.find({retraining_method:"scheduled"}, {_id:0, model_type:1, version_id:1, training_date:1, window_days:1}).sort({training_date:-1}).limit(5).pretty()' > model_versions.txt

# 2. Ensemble Weights
Write-Host "`n2. Ensemble Weights:" -ForegroundColor Yellow
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.btc_forecasts.find({ensemble_weights: {$exists:true, $ne:null}}, {_id:0, timestamp:1, ensemble_weights:1}).sort({timestamp:-1}).limit(3).pretty()' > ensemble_weights.txt

# 3. Evaluation Metrics
Write-Host "`n3. Evaluation Metrics:" -ForegroundColor Yellow
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.evaluation_metrics.find({}, {_id:0, model_type:1, timestamp:1, rmse:1, mae:1, mape:1, num_evaluated_points:1}).sort({timestamp:-1}).limit(5).pretty()' > evaluation_metrics.txt

# 4. Monitoring Summary
Write-Host "`n4. Monitoring Summary:" -ForegroundColor Yellow
Invoke-RestMethod -Method Get "http://localhost:5000/api/monitoring/summary" | ConvertTo-Json -Depth 10 > monitoring_summary.json

# 5. Portfolio Status
Write-Host "`n5. Portfolio Status:" -ForegroundColor Yellow
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/status?portfolio_id=default" | ConvertTo-Json -Depth 10 > portfolio_status.json

# 6. Portfolio Performance
Write-Host "`n6. Portfolio Performance:" -ForegroundColor Yellow
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/performance?portfolio_id=default" | ConvertTo-Json -Depth 10 > portfolio_performance.json

# 7. Forecast Example
Write-Host "`n7. Forecast Example:" -ForegroundColor Yellow
Invoke-RestMethod -Method Post -Uri http://localhost:5000/api/forecast -Headers @{"Content-Type"="application/json"} -Body '{"horizon":24}' | ConvertTo-Json -Depth 10 > forecast_example.json

Write-Host "`nData collection complete! Files saved to current directory." -ForegroundColor Green
```

---

## Quality Checklist

Before finalizing the report, verify:

- [ ] All sections are present and complete
- [ ] All screenshots are included and clearly visible
- [ ] Tables are properly formatted with borders
- [ ] Code blocks use monospace font
- [ ] All figures have captions
- [ ] Page numbers are correct
- [ ] Font sizes match specifications
- [ ] Margins are correct
- [ ] No orphaned headings
- [ ] Consistent terminology throughout
- [ ] All data/commands are accurate
- [ ] Screenshots show actual system behavior
- [ ] Report length is 3-5 pages (excluding title page)

---

## Additional Notes

- **Technical Depth**: Match the detail level of the provided system reports
- **Code Examples**: Include actual command outputs where relevant
- **Visual Clarity**: Ensure screenshots are clear and annotations are readable
- **Professional Tone**: Use academic/professional language throughout
- **Citations**: If referencing external sources, include citations
- **Appendix**: Optional - can include full API response examples if space permits

---

**End of Report Template Guide**

