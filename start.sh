#!/bin/bash

# Tuntiseuranta - Start script
# Starts both backend and frontend servers

cd "$(dirname "$0")"

echo "🚀 Starting Tuntiseuranta..."

# Kill any existing processes on ports 8000 and 5173
lsof -ti:8000 | xargs -r kill 2>/dev/null
lsof -ti:5173 | xargs -r kill 2>/dev/null

# Start backend
echo "📦 Starting backend on http://localhost:8000..."
cd backend
source venv/bin/activate
uvicorn app.main:app --reload --port 8000 &
BACKEND_PID=$!
cd ..

# Wait a moment for backend to start
sleep 2

# Start frontend
echo "🎨 Starting frontend on http://localhost:5173..."
cd frontend
npm run dev &
FRONTEND_PID=$!
cd ..

echo ""
echo "✅ Services started!"
echo "   Backend:  http://localhost:8000"
echo "   Frontend: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop all services"

# Handle Ctrl+C
trap "echo ''; echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM

# Wait for processes
wait
