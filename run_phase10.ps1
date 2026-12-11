# run_phase10.ps1
# -------------------------------------------------
# Phase 10 automated setup and execution script
# -------------------------------------------------
# 1️⃣ Ensure a supported Python is installed (3.13 or 3.14).
#    If you already have it, adjust the $PythonPath variable below.
#    Download from https://www.python.org/downloads/windows/

$PythonPath = "C:\\Users\\tejus\\AppData\\Local\\Programs\\Python\\Python313\\python.exe"
if (-Not (Test-Path $PythonPath)) {
    Write-Host "Python 3.13 not found at $PythonPath. Please install it and update the path in this script." -ForegroundColor Red
    exit 1
}

# 2️⃣ Create / activate virtual environment
$ProjectRoot = "C:\\Users\\tejus\\OneDrive\\Desktop\\implementation"
Set-Location $ProjectRoot

$VenvPath = Join-Path $ProjectRoot "venv"
if (-Not (Test-Path $VenvPath)) {
    & $PythonPath -m venv venv
    Write-Host "Virtual environment created at $VenvPath"
}

# Activate venv
$activate = Join-Path $VenvPath "Scripts\\Activate.ps1"
& $activate

# 3️⃣ Upgrade pip and install dependencies (includes ortools for supported Python)
python -m pip install --upgrade pip
pip install fastapi uvicorn[standard] requests pymysql pyjwt ortools

# 4️⃣ Prepare MySQL database (adjust credentials if needed)
#    Assumes MySQL is already installed and running locally.
#    You can edit the DB_HOST, DB_USER, DB_PASSWORD, DB_NAME values in
#    integration_backend/config/settings.py or set environment variables.

# Seed the database (runs a simple SQL script if present)
$seedFile = Join-Path $ProjectRoot "integration_backend\seed.sql"
if (Test-Path $seedFile) {
    python - <<EOF
import sqlalchemy
engine = sqlalchemy.create_engine('mysql+pymysql://mediroute_user:mediroute_pwd@localhost:3306/mediroute_db')
with open(r'$seedFile') as f:
    engine.execute(f.read())
print('Database seeded')
EOF
} else {
    Write-Host "No seed.sql found – ensure your DB already contains manager/driver accounts." -ForegroundColor Yellow
}

# 5️⃣ Start FastAPI backend (runs in background via Start-Job)
$backendJob = Start-Job -ScriptBlock {
    Set-Location "$ProjectRoot\integration_backend"
    uvicorn main:app --host 127.0.0.1 --port 8000
}
Start-Sleep -Seconds 5 # give server a moment to start

# 6️⃣ Verify health endpoint
$response = Invoke-RestMethod -Uri http://127.0.0.1:8000/api/health -Method Get -ErrorAction SilentlyContinue
if ($null -eq $response) {
    Write-Host "Health check failed – ensure MySQL is running and DB credentials are correct." -ForegroundColor Red
    Stop-Job $backendJob
    exit 1
} else {
    Write-Host "Health check OK – backend is online" -ForegroundColor Green
}

# 7️⃣ Run Phase 10 test suite
python -m pytest integration_backend/test_e2e_phase10_workflow.py -vv 2>&1 | Tee-Object -FilePath phase10_full_output.txt

# 8️⃣ Cleanup – stop the backend server
Stop-Job $backendJob
Write-Host "Phase 10 run complete. Output saved to phase10_full_output.txt" -ForegroundColor Cyan

# End of script
