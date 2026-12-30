$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
$Python = Join-Path $Root ".venv\Scripts\python.exe"

if (-not (Test-Path $Python)) {
    throw "Virtual environment not found at $Python"
}

foreach ($port in @(8000, 5173)) {
    $pids = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue |
        Select-Object -ExpandProperty OwningProcess -Unique
    foreach ($p in $pids) {
        if ($p -and $p -ne 0) {
            Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
        }
    }
}

Write-Host "Starting FastAPI backend on http://127.0.0.1:8000 ..."
$backend = Start-Process -FilePath $Python -ArgumentList "-m", "uvicorn", "src.api.main:app", "--host", "127.0.0.1", "--port", "8000" -WorkingDirectory $Root -PassThru

Write-Host "Starting Vite frontend on http://localhost:5173 ..."
$frontend = Start-Process -FilePath "npm.cmd" -ArgumentList "run", "dev" -WorkingDirectory (Join-Path $Root "frontend") -PassThru

Write-Host "Open http://localhost:5173 in your browser. Close the server windows or press Ctrl+C to stop."
Wait-Process -Id $backend.Id, $frontend.Id
