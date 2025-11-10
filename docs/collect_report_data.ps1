# Assignment 3 Report Data Collection Script
# This script collects all data needed for the Assignment 3 report

$outputDir = "report_data"
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Assignment 3 Report Data Collection" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Check if MongoDB container is running
$mongoRunning = docker ps --filter "name=bitcoin-forecast-mongo" --format "{{.Names}}"
if (-not $mongoRunning) {
    Write-Host "ERROR: MongoDB container not running!" -ForegroundColor Red
    Write-Host "Please start the containers with: docker compose up -d" -ForegroundColor Yellow
    exit 1
}

# Check if backend is accessible
try {
    $ping = Invoke-RestMethod -Method Get -Uri "http://localhost:5000/api/ping" -TimeoutSec 5
    Write-Host "✓ Backend is accessible" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Backend not accessible at http://localhost:5000" -ForegroundColor Red
    Write-Host "Please ensure the backend container is running" -ForegroundColor Yellow
    exit 1
}

Write-Host ""
Write-Host "Collecting data..." -ForegroundColor Yellow
Write-Host ""

# 1. Model Versions with Retraining Metadata
Write-Host "[1/10] Collecting model versions..." -ForegroundColor Cyan
$modelVersionsQuery = @'
db.model_versions.find(
    {retraining_method: "scheduled"}, 
    {_id: 0, model_type: 1, version_id: 1, training_date: 1, window_days: 1, is_active: 1}
).sort({training_date: -1}).limit(5).pretty()
'@
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval $modelVersionsQuery > "$outputDir/1_model_versions.txt"
Write-Host "  -> Saved to: $outputDir/1_model_versions.txt" -ForegroundColor Gray

# 2. Active Model Versions
Write-Host "[2/10] Collecting active model versions..." -ForegroundColor Cyan
$activeModelsQuery = @'
db.model_versions.find(
    {is_active: true}, 
    {_id: 0, model_type: 1, version_id: 1, training_date: 1, performance_metrics: 1}
).sort({training_date: -1}).limit(3).pretty()
'@
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval $activeModelsQuery > "$outputDir/2_active_models.txt"
Write-Host "  -> Saved to: $outputDir/2_active_models.txt" -ForegroundColor Gray

# 3. Ensemble Weights
Write-Host "[3/10] Collecting ensemble weights..." -ForegroundColor Cyan
$ensembleQuery = @'
db.btc_forecasts.find(
    {ensemble_weights: {$exists: true, $ne: null}}, 
    {_id: 0, timestamp: 1, ensemble_weights: 1}
).sort({timestamp: -1}).limit(3).pretty()
'@
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval $ensembleQuery > "$outputDir/3_ensemble_weights.txt"
Write-Host "  -> Saved to: $outputDir/3_ensemble_weights.txt" -ForegroundColor Gray

# 4. Evaluation Metrics
Write-Host "[4/10] Collecting evaluation metrics..." -ForegroundColor Cyan
$evalMetricsQuery = @'
db.evaluation_metrics.find(
    {}, 
    {_id: 0, model_type: 1, timestamp: 1, rmse: 1, mae: 1, mape: 1, num_evaluated_points: 1}
).sort({timestamp: -1}).limit(10).pretty()
'@
docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval $evalMetricsQuery > "$outputDir/4_evaluation_metrics.txt"
Write-Host "  -> Saved to: $outputDir/4_evaluation_metrics.txt" -ForegroundColor Gray

# 5. Monitoring Summary
Write-Host "[5/10] Collecting monitoring summary..." -ForegroundColor Cyan
try {
    $monitoringSummary = Invoke-RestMethod -Method Get "http://localhost:5000/api/monitoring/summary"
    $monitoringSummary | ConvertTo-Json -Depth 10 | Out-File "$outputDir/5_monitoring_summary.json" -Encoding UTF8
    Write-Host "  -> Saved to: $outputDir/5_monitoring_summary.json" -ForegroundColor Gray
} catch {
    Write-Host "  [WARNING] Could not fetch monitoring summary" -ForegroundColor Yellow
    "Error: $_" | Out-File "$outputDir/5_monitoring_summary_error.txt"
}

# 6. Monitoring Metrics (for charts)
Write-Host "[6/10] Collecting monitoring metrics..." -ForegroundColor Cyan
try {
    $monitoringMetrics = Invoke-RestMethod -Method Get "http://localhost:5000/api/monitoring/metrics?days_back=30"
    $monitoringMetrics | ConvertTo-Json -Depth 10 | Out-File "$outputDir/6_monitoring_metrics.json" -Encoding UTF8
    Write-Host "  -> Saved to: $outputDir/6_monitoring_metrics.json" -ForegroundColor Gray
} catch {
    Write-Host "  [WARNING] Could not fetch monitoring metrics" -ForegroundColor Yellow
    "Error: $_" | Out-File "$outputDir/6_monitoring_metrics_error.txt"
}

# 7. Portfolio Status
Write-Host "[7/10] Collecting portfolio status..." -ForegroundColor Cyan
try {
    $portfolioStatus = Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/status?portfolio_id=default"
    $portfolioStatus | ConvertTo-Json -Depth 10 | Out-File "$outputDir/7_portfolio_status.json" -Encoding UTF8
    Write-Host "  -> Saved to: $outputDir/7_portfolio_status.json" -ForegroundColor Gray
} catch {
    Write-Host "  [WARNING] Could not fetch portfolio status" -ForegroundColor Yellow
    "Error: $_" | Out-File "$outputDir/7_portfolio_status_error.txt"
}

# 8. Portfolio Performance
Write-Host "[8/10] Collecting portfolio performance..." -ForegroundColor Cyan
try {
    $portfolioPerf = Invoke-RestMethod -Method Get "http://localhost:5000/api/portfolio/performance?portfolio_id=default"
    $portfolioPerf | ConvertTo-Json -Depth 10 | Out-File "$outputDir/8_portfolio_performance.json" -Encoding UTF8
    Write-Host "  -> Saved to: $outputDir/8_portfolio_performance.json" -ForegroundColor Gray
} catch {
    Write-Host "  [WARNING] Could not fetch portfolio performance" -ForegroundColor Yellow
    "Error: $_" | Out-File "$outputDir/8_portfolio_performance_error.txt"
}

# 9. Forecast Example
Write-Host "[9/10] Generating sample forecast..." -ForegroundColor Cyan
try {
    $forecast = Invoke-RestMethod -Method Post -Uri "http://localhost:5000/api/forecast" -Headers @{"Content-Type"="application/json"} -Body '{"horizon":24}'
    $forecast | ConvertTo-Json -Depth 10 | Out-File "$outputDir/9_forecast_example.json" -Encoding UTF8
    Write-Host "  -> Saved to: $outputDir/9_forecast_example.json" -ForegroundColor Gray
    Write-Host "  -> Prediction ID: $($forecast.prediction_id)" -ForegroundColor Gray
} catch {
    Write-Host "  [WARNING] Could not generate forecast" -ForegroundColor Yellow
    "Error: $_" | Out-File "$outputDir/9_forecast_example_error.txt"
}

# 10. Evaluation Example
Write-Host "[10/10] Collecting evaluation example..." -ForegroundColor Cyan
try {
    $evaluation = Invoke-RestMethod -Method Post -Uri "http://localhost:5000/api/evaluation/evaluate" -Headers @{"Content-Type"="application/json"} -Body '{"days_back":7}'
    $evaluation | ConvertTo-Json -Depth 10 | Out-File "$outputDir/10_evaluation_example.json" -Encoding UTF8
    Write-Host "  -> Saved to: $outputDir/10_evaluation_example.json" -ForegroundColor Gray
} catch {
    Write-Host "  [WARNING] Could not run evaluation" -ForegroundColor Yellow
    "Error: $_" | Out-File "$outputDir/10_evaluation_example_error.txt"
}

# Summary Statistics
Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "Collection Summary" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan

# Count documents
$modelCount = (docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval "db.model_versions.countDocuments()").Trim()
$evalCount = (docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval "db.evaluation_metrics.countDocuments()").Trim()
$forecastCount = (docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval "db.btc_forecasts.countDocuments()").Trim()
$histCount = (docker exec -i bitcoin-forecast-mongo-1 mongosh bitcoin_forecast --quiet --eval "db.btc_historical.countDocuments()").Trim()

Write-Host "Database Statistics:" -ForegroundColor Yellow
Write-Host "  Model Versions: $modelCount" -ForegroundColor White
Write-Host "  Evaluation Metrics: $evalCount" -ForegroundColor White
Write-Host "  Forecasts: $forecastCount" -ForegroundColor White
Write-Host "  Historical Data Points: $histCount" -ForegroundColor White

Write-Host ""
Write-Host "All data collected successfully!" -ForegroundColor Green
Write-Host "Data files saved to: $outputDir/" -ForegroundColor Green
Write-Host ""
Write-Host "Next Steps:" -ForegroundColor Yellow
Write-Host "1. Review the collected data files" -ForegroundColor White
Write-Host "2. Capture screenshots as specified in ASSIGNMENT_3_REPORT_TEMPLATE.md" -ForegroundColor White
Write-Host "3. Use the template to generate your PDF report" -ForegroundColor White
Write-Host ""

