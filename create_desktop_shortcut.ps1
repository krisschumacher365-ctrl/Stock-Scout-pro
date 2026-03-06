# PowerShell script to create desktop shortcut
# Run this with: powershell -ExecutionPolicy Bypass -File create_desktop_shortcut.ps1

$DesktopPath = [Environment]::GetFolderPath("Desktop")
$ShortcutPath = Join-Path $DesktopPath "Quantum Stock Analyzer.lnk"
$TargetPath = "C:\Users\kriss\stocks\stock-analyzer\launch_dashboard.bat"
$WorkingDir = "C:\Users\kriss\stocks\stock-analyzer"

$WScriptShell = New-Object -ComObject WScript.Shell
$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)
$Shortcut.TargetPath = $TargetPath
$Shortcut.WorkingDirectory = $WorkingDir
$Shortcut.Description = "Quantum Market Intelligence Terminal"

# Use a chart/graph icon from Windows
$Shortcut.IconLocation = "C:\Windows\System32\imageres.dll,109"

$Shortcut.Save()

Write-Host ""
Write-Host "========================================================================================" -ForegroundColor Cyan
Write-Host "  DESKTOP SHORTCUT CREATED SUCCESSFULLY!" -ForegroundColor Green
Write-Host "========================================================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "  Location: $ShortcutPath" -ForegroundColor Yellow
Write-Host "  Icon: Chart/Graph from Windows" -ForegroundColor Yellow
Write-Host ""
Write-Host "  Double-click the desktop icon to launch your Quantum Stock Analyzer!" -ForegroundColor White
Write-Host ""
Write-Host "  To change the icon:" -ForegroundColor Cyan
Write-Host "    1. Right-click the shortcut -> Properties" -ForegroundColor White
Write-Host "    2. Click 'Change Icon'" -ForegroundColor White
Write-Host "    3. Browse to: C:\Windows\System32\imageres.dll" -ForegroundColor White
Write-Host "    4. Choose from 200+ icons (try #109, #174, or #3)" -ForegroundColor White
Write-Host ""
Write-Host "========================================================================================" -ForegroundColor Cyan
Write-Host ""
