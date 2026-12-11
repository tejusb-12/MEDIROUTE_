@echo off
title MediRoute Platform Launcher
setlocal EnableDelayedExpansion

echo ======================================================================
echo    MEDIROUTE - Three-Engine Pharmaceutical Delivery Platform
echo ======================================================================
echo.

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

:: ---------------------------------------------------------
:: 1. Verify & Start MySQL (Port 3306)
:: ---------------------------------------------------------
echo [1/3] Checking MySQL database engine...
netstat -ano | findstr /R ":3306 " >nul
if %errorlevel% neq 0 (
    echo       MySQL is not running. Starting XAMPP MySQL daemon...
    pushd "C:\xampp"
    start "MediRoute MySQL" /min cmd /c "mysql\bin\mysqld.exe --defaults-file=mysql\bin\my.ini --standalone"
    popd
    echo       Waiting for MySQL to bind to port 3306...
    set /a timeout_count=0
    :wait_mysql
    timeout /t 1 /nobreak >nul
    netstat -ano | findstr /R ":3306 " >nul
    if %errorlevel% neq 0 (
        set /a timeout_count+=1
        if !timeout_count! leq 10 goto wait_mysql
        echo [WARNING] MySQL took longer than expected to start.
    ) else (
        echo [SUCCESS] MySQL is online and accepting connections (Port 3306).
    )
) else (
    echo [SUCCESS] MySQL is already online (Port 3306).
)

:: ---------------------------------------------------------
:: 2. Verify & Start FastAPI Integration Gateway (Port 8000)
:: ---------------------------------------------------------
echo.
echo [2/3] Checking FastAPI Integration Gateway...
netstat -ano | findstr /R ":8000 " >nul
if %errorlevel% neq 0 (
    echo       Starting FastAPI backend server on http://127.0.0.1:8000...
    start "MediRoute Backend (Port 8000)" cmd /k "cd /d "%PROJECT_DIR%" && .venv\Scripts\uvicorn.exe main:app --app-dir integration_backend --host 127.0.0.1 --port 8000"
    timeout /t 2 /nobreak >nul
    echo [SUCCESS] FastAPI Backend launched.
) else (
    echo [SUCCESS] FastAPI Backend is already running (Port 8000).
)

:: ---------------------------------------------------------
:: 3. Verify & Start React Vite Frontend (Port 5173)
:: ---------------------------------------------------------
echo.
echo [3/3] Checking React Vite UI...
netstat -ano | findstr /R ":5173 " >nul
if %errorlevel% neq 0 (
    echo       Starting React frontend on http://localhost:5173...
    start "MediRoute Frontend (Port 5173)" cmd /k "cd /d "%PROJECT_DIR%\engine1_wt" && npm run dev"
    timeout /t 2 /nobreak >nul
    echo [SUCCESS] React UI launched.
) else (
    echo [SUCCESS] React UI is already running (Port 5173).
)

echo.
echo ======================================================================
echo    ALL THREE ENGINES ARE READY!
echo    - Frontend UI:  http://localhost:5173
echo    - Backend API:  http://localhost:8000/docs
echo    - MySQL DBMS:   127.0.0.1:3306
echo ======================================================================
echo.
echo Opening MediRoute in your default browser...
start http://localhost:5173

