#!/bin/bash

# AutoFeature Startup Script
# Starts both the Flask backend and React frontend

set -e

PROJECT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$PROJECT_DIR/backend"
FRONTEND_DIR="$PROJECT_DIR/frontend"

# Colors for output
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo -e "${BLUE}Starting AutoFeature...${NC}"

# Check if virtual environment exists
if [ ! -d "$PROJECT_DIR/.venv" ]; then
    echo -e "${BLUE}Creating Python virtual environment...${NC}"
    python3 -m venv "$PROJECT_DIR/.venv"
fi

# Activate virtual environment and install backend dependencies
echo -e "${BLUE}Installing backend dependencies...${NC}"
source "$PROJECT_DIR/.venv/bin/activate"
pip install -q -r "$BACKEND_DIR/requirements.txt"

# Start backend in background
echo -e "${GREEN}Starting Flask backend on http://localhost:5000${NC}"
cd "$BACKEND_DIR"
FLASK_DEBUG=true python app.py &
BACKEND_PID=$!

# Give backend time to start
sleep 2

# Install frontend dependencies if needed
if [ ! -d "$FRONTEND_DIR/node_modules" ]; then
    echo -e "${BLUE}Installing frontend dependencies...${NC}"
    cd "$FRONTEND_DIR"
    npm install
fi

# Start frontend
echo -e "${GREEN}Starting React frontend on http://localhost:5173${NC}"
cd "$FRONTEND_DIR"
npm run dev &
FRONTEND_PID=$!

echo -e "${GREEN}AutoFeature is running!${NC}"
echo -e "  Backend:  http://localhost:5000"
echo -e "  Frontend: http://localhost:5173"
echo ""
echo "Press Ctrl+C to stop both servers"

# Handle shutdown
cleanup() {
    echo -e "\n${BLUE}Shutting down...${NC}"
    kill $BACKEND_PID 2>/dev/null || true
    kill $FRONTEND_PID 2>/dev/null || true
    exit 0
}

trap cleanup SIGINT SIGTERM

# Wait for processes
wait
