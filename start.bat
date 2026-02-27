@echo off
echo ========================================
echo  QuantBuilder - Starting Services
echo ========================================

:: Check if backend .env exists
if not exist "backend\.env" (
    echo [WARNING] backend\.env not found!
    echo Copying .env.example to .env...
    copy "backend\.env.example" "backend\.env"
    echo Please edit backend\.env and add your Alpaca API keys, then restart.
    echo Opening .env for editing...
    notepad "backend\.env"
    pause
)

echo.
echo Starting Backend (FastAPI on port 8000)...
start "QuantBuilder Backend" cmd /k "cd backend && (if not exist venv python -m venv venv) && venv\Scripts\activate && pip install -r requirements.txt -q && python -m uvicorn app.main:app --reload --port 8000 --host 0.0.0.0"

echo Waiting 3 seconds for backend to initialize...
timeout /t 3 /nobreak >nul

echo.
echo Starting Frontend (Next.js on port 3000)...
start "QuantBuilder Frontend" cmd /k "cd frontend && npm install --silent && npm run dev"

echo.
echo ========================================
echo  QuantBuilder is starting!
echo  Backend:  http://localhost:8000
echo  API Docs: http://localhost:8000/docs
echo  Frontend: http://localhost:3000
echo ========================================
echo.
echo Press any key to open the dashboard in your browser...
pause >nul
start http://localhost:3000
