# Launch both EduAL-KG backend (FastAPI :8000) and frontend (Vite :5173)
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Starting EduAL-KG Backend on http://127.0.0.1:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend'; .\.venv\Scripts\python.exe -m uvicorn api:app --host 127.0.0.1 --port 8000"
Start-Sleep -Seconds 2
Write-Host "Starting EduAL-KG Frontend on http://localhost:5173 ..." -ForegroundColor Green
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend'; npm run dev"
Write-Host "Done! Open http://localhost:5173 in your browser." -ForegroundColor Yellow
