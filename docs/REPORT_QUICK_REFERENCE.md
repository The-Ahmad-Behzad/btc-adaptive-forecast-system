# Assignment 3 Report - Quick Reference Guide

## Report Structure (3-5 pages)

1. **Adaptive/Continuous Learning Mechanism** (1-1.5 pages)
2. **Evaluation and Monitoring Approach** (1-1.5 pages)
3. **Portfolio Management Strategy and Performance Visualization** (1-1.5 pages)
4. **Screenshots and Sample Runs** (0.5-1 page)

---

## Key Formatting Rules

### Fonts
- **Body Text**: Arial/Calibri, 11pt
- **H1 (Main Sections)**: 16pt, Bold
- **H2 (Subsections)**: 14pt, Bold
- **H3 (Sub-subsections)**: 12pt, Bold
- **Code**: Courier New, 10pt

### Layout
- **Margins**: 2.5cm all around (left: 3cm)
- **Line Spacing**: 1.15
- **Text Alignment**: Justified (body), Left (headings)
- **Page Numbers**: Bottom center, start from page 2

### Screenshots
- **Resolution**: 300 DPI minimum
- **Max Width**: 16cm
- **Border**: 1pt solid black (optional)
- **Caption**: Below image, 10pt italic, centered

---

## Required Screenshots (5 total)

1. **Monitoring Dashboard - Three Metrics Charts**
   - Location: Monitoring tab → Metrics section
   - Shows: RMSE, MAE, MAPE charts (vertical layout)

2. **Monitoring Dashboard - Candlestick with Error Overlays**
   - Location: Monitoring tab → Candlestick chart
   - Shows: Historical candles, predictions, error bands (RMSE/MAE/MAPE)

3. **Portfolio Dashboard - Status and Performance**
   - Location: Portfolio tab → Main view
   - Shows: Status cards, performance metrics, value chart

4. **Portfolio Dashboard - Value Growth Chart**
   - Location: Portfolio tab → Portfolio Value Over Time
   - Shows: Line chart of portfolio value progression

5. **Forecast Tab - Candlestick Chart** (optional, for comparison)
   - Location: Forecast tab
   - Shows: Historical + forecast overlays

---

## Key Data Points to Include

### Section 1: Adaptive Learning
- Model version metadata (retraining_method: "scheduled")
- Ensemble weights distribution
- Retraining frequency and window size
- Model version tracking examples

### Section 2: Evaluation & Monitoring
- Evaluation metrics (RMSE, MAE, MAPE) examples
- Monitoring API responses
- Error overlay visualization explanation
- Retrospective evaluation capability

### Section 3: Portfolio Management
- Portfolio status structure
- Trading strategy types
- Performance metrics (returns, volatility, Sharpe ratio)
- Transaction history examples

### Section 4: Screenshots
- All 5 screenshots with proper captions
- Brief explanation of what each shows

---

## Data Collection Commands

Run `docs/collect_report_data.ps1` to automatically collect all data, or use these commands manually:

```powershell
# Model Versions
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.model_versions.find({retraining_method:"scheduled"}).limit(5).pretty()'

# Ensemble Weights
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.btc_forecasts.find({ensemble_weights: {$exists:true}}).sort({timestamp:-1}).limit(3).pretty()'

# Evaluation Metrics
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --eval 'db.evaluation_metrics.find({}).sort({timestamp:-1}).limit(10).pretty()'

# Monitoring Summary
Invoke-RestMethod -Method Get "http://localhost:5000/api/monitoring/summary"

# Portfolio Status
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/status?portfolio_id=default"

# Portfolio Performance
Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/performance?portfolio_id=default"
```

---

## Report Generation Workflow

1. **Collect Data**: Run `collect_report_data.ps1`
2. **Capture Screenshots**: Follow screenshot placeholders in template
3. **Review Template**: Read `ASSIGNMENT_3_REPORT_TEMPLATE.md` thoroughly
4. **Generate Report**: Use template with collected data
5. **Apply Formatting**: Follow font and layout specifications
6. **Review**: Check quality checklist before finalizing

---

## Common Issues & Solutions

| Issue | Solution |
|-------|----------|
| No evaluation data | Run retrospective evaluation: `POST /api/evaluation/retrospective` |
| Empty portfolio | Initialize portfolio: `POST /api/portfolio/initialize` |
| No model versions | Generate a forecast: `POST /api/forecast` |
| Screenshots too large | Resize to max 16cm width, maintain aspect ratio |
| Missing error overlays | Ensure evaluation data exists, refresh chart |

---

## Quality Checklist

Before submitting, verify:
- [ ] All 4 sections present
- [ ] All 5 screenshots included
- [ ] Font sizes correct (11pt body, 16pt H1, etc.)
- [ ] Margins correct (2.5cm)
- [ ] Page numbers present
- [ ] All figures have captions
- [ ] Tables properly formatted
- [ ] Code blocks use monospace font
- [ ] Report length: 3-5 pages
- [ ] No orphaned headings
- [ ] Consistent terminology

---

**For detailed instructions, see: `ASSIGNMENT_3_REPORT_TEMPLATE.md`**

