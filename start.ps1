# Empire of Nations - Start both backend (FastAPI) and frontend (React)
# Usage: .\start.ps1

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "=== Empire of Nations ===" -ForegroundColor Yellow
Write-Host ""

# Start backend (FastAPI) on port 8001
Write-Host "[1/2] Starting FastAPI backend on http://localhost:8001 ..." -ForegroundColor Cyan
$backendProcess = Start-Process -FilePath "$projectRoot\backend\venv\Scripts\python.exe" `
    -ArgumentList "-m", "uvicorn", "app.main:app", "--reload", "--host", "0.0.0.0", "--port", "8001" `
    -WorkingDirectory "$projectRoot\backend" `
    -PassThru -WindowStyle Minimized

# Start frontend (React + Vite) on port 5174
Write-Host "[2/2] Starting React frontend on http://localhost:5174 ..." -ForegroundColor Cyan
$frontendProcess = Start-Process -FilePath "npm" `
    -ArgumentList "run", "dev", "--", "--port", "5174" `
    -WorkingDirectory "$projectRoot\frontend" `
    -PassThru -WindowStyle Minimized

Write-Host ""
Write-Host "Both servers started!" -ForegroundColor Green
Write-Host "  Backend (FastAPI):  http://localhost:8001      (PID: $($backendProcess.Id))"
Write-Host "  Frontend (React):   http://localhost:5174     (PID: $($frontendProcess.Id))"
Write-Host ""
Write-Host "Open http://localhost:5174 in your browser to use the app." -ForegroundColor Yellow
Write-Host "Press Ctrl+C to stop both servers."

try {
    while ($true) {
        Start-Sleep -Seconds 5
        if ($backendProcess.HasExited) {
            Write-Host "Backend stopped!" -ForegroundColor Red
            break
        }
        if ($frontendProcess.HasExited) {
            Write-Host "Frontend stopped!" -ForegroundColor Red
            break
        }
    }
} finally {
    Write-Host "Stopping servers..." -ForegroundColor Yellow
    if (!$backendProcess.HasExited) { Stop-Process -Id $backendProcess.Id -Force -ErrorAction SilentlyContinue }
    if (!$frontendProcess.HasExited) { Stop-Process -Id $frontendProcess.Id -Force -ErrorAction SilentlyContinue }
    Write-Host "Done." -ForegroundColor Yellow
}
