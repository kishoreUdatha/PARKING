@echo off
echo Starting Smart Parking Management System (Development Mode)
echo.

REM Activate virtual environment
call venv\Scripts\activate

REM Start Flask backend in background
echo Starting Flask backend...
start cmd /k "python app.py"

REM Wait a bit for backend to start
timeout /t 3

REM Start React frontend
echo Starting React frontend...
cd frontend
start cmd /k "npm run dev"

echo.
echo Both services are starting...
echo Backend: http://localhost:5000
echo Frontend: http://localhost:3000
echo.
pause
