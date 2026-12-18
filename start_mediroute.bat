@echo off
title MediRoute Platform Launcher
setlocal EnableDelayedExpansion

set "PROJECT_DIR=%~dp0"
if "%PROJECT_DIR:~-1%"=="\" set "PROJECT_DIR=%PROJECT_DIR:~0,-1%"

set "PYTHON_BIN=%PROJECT_DIR%\.venv\Scripts\python.exe"
if not exist "%PYTHON_BIN%" set "PYTHON_BIN=python"

set "MYSQLD_BIN="
for /f "delims=" %%I in ('where mysqld.exe 2^>nul') do if not defined MYSQLD_BIN set "MYSQLD_BIN=%%I"
if not defined MYSQLD_BIN if defined MYSQL_HOME if exist "%MYSQL_HOME%\bin\mysqld.exe" set "MYSQLD_BIN=%MYSQL_HOME%\bin\mysqld.exe"
if not defined MYSQLD_BIN if exist "%SystemDrive%\xampp\mysql\bin\mysqld.exe" set "MYSQLD_BIN=%SystemDrive%\xampp\mysql\bin\mysqld.exe"

netstat -ano | findstr /R ":3306 " >nul
if %errorlevel% neq 0 (
    if defined MYSQLD_BIN (
        for %%D in ("!MYSQLD_BIN!\..") do set "MYSQL_ROOT=%%~fD"
        start "MediRoute MySQL" /min cmd /c ""!MYSQLD_BIN!" --defaults-file="!MYSQL_ROOT!\my.ini" --standalone"
        timeout /t 3 /nobreak >nul
    ) else (
        echo [WARN] mysqld.exe not found on PATH or MYSQL_HOME. Ensure MySQL is running on port 3306.
    )
)

netstat -ano | findstr /R ":8000 " >nul
if %errorlevel% neq 0 (
    start "MediRoute Backend (8000)" cmd /k "cd /d "%PROJECT_DIR%" && "%PYTHON_BIN%" -m uvicorn main:app --app-dir integration_backend --host 127.0.0.1 --port 8000"
    timeout /t 2 /nobreak >nul
)

netstat -ano | findstr /R ":5173 " >nul
if %errorlevel% neq 0 (
    start "MediRoute Frontend (5173)" cmd /k "cd /d "%PROJECT_DIR%\engine1_wt" && npm run dev"
    timeout /t 2 /nobreak >nul
)

echo Frontend: http://localhost:5173
echo Backend:  http://localhost:8000/docs
start http://localhost:5173
