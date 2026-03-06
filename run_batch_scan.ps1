# Run Batch Stock Scanner
# This script scans all stocks in alphabetical batches and generates a comprehensive report

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "                         BATCH STOCK SCANNER                                    " -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "This will scan ALL stocks in batches (A-E, F-J, K-O, P-T, U-Z)" -ForegroundColor Yellow
Write-Host "Estimated time: 30-60 minutes depending on your internet speed" -ForegroundColor Yellow
Write-Host ""

$response = Read-Host "Press ENTER to start, or Ctrl+C to cancel"

Write-Host ""
Write-Host "Starting batch scan..." -ForegroundColor Green
Write-Host ""

# Run the Python batch scanner
C:/Users/kriss/AppData/Local/Microsoft/WindowsApps/python3.13.exe run_batch_scan.py

Write-Host ""
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host "                         SCAN COMPLETE!                                         " -ForegroundColor Cyan
Write-Host "================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Check the 'reports' folder for your HTML report" -ForegroundColor Green
Write-Host ""

Read-Host "Press ENTER to exit"
