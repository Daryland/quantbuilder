#!/bin/bash
echo "========================================"
echo " QuantBuilder - Starting Services"
echo "========================================"

# Check if .env exists
if [ ! -f "backend/.env" ]; then
    echo "[WARNING] backend/.env not found!"
    cp backend/.env.example backend/.env
    echo "Copied .env.example to .env — please add your Alpaca API keys"
fi

# Backend
echo "Starting backend on port 8000..."
cd backend
if [ ! -d "venv" ]; then
    python3 -m venv venv
fi
source venv/bin/activate
pip install -r requirements.txt -q
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

sleep 2

# Frontend
echo "Starting frontend on port 3000..."
cd frontend
npm install --silent
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "========================================"
echo " Backend:  http://localhost:8000"
echo " API Docs: http://localhost:8000/docs"
echo " Frontend: http://localhost:3000"
echo "========================================"
echo ""
echo "Press Ctrl+C to stop all services"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null" EXIT
wait
