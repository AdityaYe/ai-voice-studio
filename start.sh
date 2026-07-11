#!/bin/bash

echo "======================================="
echo "Starting VibeVoice Studio..."
echo "======================================="

cleanup() {
    echo ""
    echo "Stopping servers..."
    [ -n "$BACKEND_PID" ] && kill $BACKEND_PID
    [ -n "$FRONTEND_PID" ] && kill $FRONTEND_PID
    exit
}

trap cleanup SIGINT SIGTERM

echo "Starting Backend Server..."
source venv/bin/activate
(cd backend && uvicorn main:app --reload) &
BACKEND_PID=$!

echo "Starting Frontend Server..."
(cd frontend && npm run dev) &
FRONTEND_PID=$!

echo ""
echo "Servers are starting..."
echo "Press Ctrl+C to stop both servers."

sleep 2

URL="http://localhost:5173/"
if [[ "$OSTYPE" == "darwin"* ]]; then
    open "$URL"
elif [[ "$OSTYPE" == "linux-gnu"* ]]; then
    if command -v xdg-open > /dev/null; then
        xdg-open "$URL"
    else
        echo "Please open $URL in your browser."
    fi
else
    echo "Please open $URL in your browser."
fi

wait