$ErrorActionPreference = "Stop"
$ProjectRoot = if ($PSScriptRoot) { $PSScriptRoot } else { (Get-Location).Path }
Set-Location $ProjectRoot

$VenvPython = Join-Path $ProjectRoot ".venv\Scripts\python.exe"
$PythonExe = if (Test-Path $VenvPython) { $VenvPython } elseif (Get-Command python -ErrorAction SilentlyContinue) { "python" } else { throw "Python interpreter not found on PATH or .venv." }

$backendJob = Start-Job -ScriptBlock {
    param($root, $py)
    Set-Location $root
    & $py -m uvicorn main:app --app-dir integration_backend --host 127.0.0.1 --port 8000
} -ArgumentList $ProjectRoot, $PythonExe

Start-Sleep -Seconds 3

$health = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -Method Get -ErrorAction SilentlyContinue
if (-not $health) {
    Stop-Job $backendJob
    Remove-Job $backendJob
    throw "Backend health check failed on http://127.0.0.1:8000/api/health"
}

& $PythonExe -m pytest integration_backend/test_integration.py integration_backend/test_scheduling_intelligence.py integration_backend/test_driver_operations_workflow.py -q
& $PythonExe integration_backend/test_e2e_phase10_workflow.py

Stop-Job $backendJob
Remove-Job $backendJob
