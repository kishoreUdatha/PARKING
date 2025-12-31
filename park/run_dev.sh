#!/bin/bash

echo "Starting Smart Parking Management System (Development Mode)"
echo ""

# Activate virtual environment
source venv/bin/activate

# Start Flask backend in background
echo "Starting Flask backend..."
python app.py &
BACKEND_PID=$!

# Wait a bit for backend to start
sleep 3

# Start React frontend
echo "Starting React frontend..."
cd frontend
npm run dev &
FRONTEND_PID=$!

echo ""
echo "Both services are running..."
echo "Backend: http://localhost:5000"
echo "Frontend: http://localhost:3000"
echo ""
echo "Press Ctrl+C to stop all services"

# Trap Ctrl+C and kill both processes
trap "kill $BACKEND_PID $FRONTEND_PID; exit" INT

wait
