@echo off
REM ============================================================
REM  Stock Scout Pro - Headless Automation
REM  Runs scan + price updates without GUI
REM  Schedule via Windows Task Scheduler (see below)
REM ============================================================
REM
REM  TASK SCHEDULER SETUP:
REM  1. Open Task Scheduler (taskschd.msc)
REM  2. Create Task (not Basic Task)
REM  3. General tab:
REM     - Name: "Stock Scout Morning Scan" / "Stock Scout Evening Scan"
REM     - Check "Run whether user is logged on or not"
REM     - Check "Run with highest privileges"
REM  4. Triggers tab:
REM     - Morning: Weekly, Mon-Fri, 5:16 AM
REM     - Evening: Weekly, Mon-Fri, 8:45 PM
REM  5. Actions tab:
REM     - Action: Start a program
REM     - Program: C:\Users\kriss\stocks\stock-analyzer\run_headless.bat
REM     - Arguments: (leave blank for default, or: scan_only / update_only)
REM     - Start in: C:\Users\kriss\stocks\stock-analyzer
REM  6. Conditions tab:
REM     - UNCHECK "Start only if on AC power"
REM     - Check "Wake the computer to run this task"
REM  7. Settings tab:
REM     - Check "Allow task to be run on demand"
REM     - Stop task if it runs longer than: 2 hours
REM ============================================================

cd /d "%~dp0"
setlocal

set LOGDIR=automation_logs
set LOGFILE=%LOGDIR%\headless_%date:~-4,4%-%date:~-10,2%-%date:~-7,2%.log
if not exist %LOGDIR% mkdir %LOGDIR%

echo ============================================================ >> %LOGFILE%
echo  Headless Run Started: %date% %time% >> %LOGFILE%
echo  Mode: %1 >> %LOGFILE%
echo ============================================================ >> %LOGFILE%

REM Check mode argument
if "%1"=="update_only" goto :UPDATE_ONLY
if "%1"=="scan_only" goto :SCAN_ONLY

REM Default: Run both scan and update
:FULL_RUN
echo [%time%] Starting full run (scan + update)... >> %LOGFILE%

echo [%time%] Phase 1: Running headless scanner... >> %LOGFILE%
python headless_scanner.py --scan both --max 500 --auto >> %LOGFILE% 2>&1
echo [%time%] Scanner exit code: %ERRORLEVEL% >> %LOGFILE%

echo [%time%] Phase 2: Updating prediction prices... >> %LOGFILE%
python headless_price_updater.py --needs-outcome >> %LOGFILE% 2>&1
echo [%time%] Price updater exit code: %ERRORLEVEL% >> %LOGFILE%

echo [%time%] Phase 3: Updating recent predictions current prices... >> %LOGFILE%
python headless_price_updater.py --recent 7 >> %LOGFILE% 2>&1
echo [%time%] Recent updater exit code: %ERRORLEVEL% >> %LOGFILE%

echo [%time%] Phase 4: Running ML pipeline (import + analyze)... >> %LOGFILE%
python headless_ml_pipeline.py >> %LOGFILE% 2>&1
echo [%time%] ML pipeline exit code: %ERRORLEVEL% >> %LOGFILE%

goto :DONE

:SCAN_ONLY
echo [%time%] Running scan only... >> %LOGFILE%
python headless_scanner.py --scan both --max 500 --auto >> %LOGFILE% 2>&1
echo [%time%] Scanner exit code: %ERRORLEVEL% >> %LOGFILE%
goto :DONE

:UPDATE_ONLY
echo [%time%] Running price update only... >> %LOGFILE%
python headless_price_updater.py --needs-outcome >> %LOGFILE% 2>&1
echo [%time%] Outcome updater exit code: %ERRORLEVEL% >> %LOGFILE%
python headless_price_updater.py --recent 7 >> %LOGFILE% 2>&1
echo [%time%] Recent updater exit code: %ERRORLEVEL% >> %LOGFILE%
goto :DONE

:DONE
echo [%time%] Headless run complete. >> %LOGFILE%
echo ============================================================ >> %LOGFILE%
echo. >> %LOGFILE%

endlocal
