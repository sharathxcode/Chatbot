@echo off
echo Starting Personal AI Notes Assistant - Frontend
cd frontend
if not exist node_modules (
    echo Installing npm packages...
    call npm install
)
echo.
echo Frontend starting at http://127.0.0.1:5173
echo.
call npm run dev
pause
