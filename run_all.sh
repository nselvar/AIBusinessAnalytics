#!/bin/bash
# Script to run both InsightForge backend (FastAPI) and frontend (Next.js) in development mode
# Usage: ./run_all.sh

# Check if PostgreSQL is running on port 5432
if ! pg_isready -q -h localhost -p 5432; then
  echo "PostgreSQL is not running on port 5432. Attempting to start..."
  # Try Homebrew
  if command -v brew >/dev/null 2>&1; then
    POSTGRES_FORMULA=$(brew list | grep '^postgresql' | head -n1)
    if [ -z "$POSTGRES_FORMULA" ]; then
      echo "No Homebrew PostgreSQL formula installed. Please install PostgreSQL with Homebrew or use Postgres.app."
    else
      echo "Attempting to start PostgreSQL with Homebrew formula: $POSTGRES_FORMULA ..."
      brew services start $POSTGRES_FORMULA
      sleep 3
    fi
  fi
  # Try Postgres.app
  if [ -d "/Applications/Postgres.app" ]; then
    echo "Attempting to start PostgreSQL with Postgres.app..."
    open -a Postgres
    sleep 3
  fi
  # Wait and check again
  for i in {1..10}; do
    if pg_isready -q -h localhost -p 5432; then
      echo "PostgreSQL started successfully."
      break
    fi
    echo "Waiting for PostgreSQL to start... ($i/10)"
    sleep 1
  done
  if ! pg_isready -q -h localhost -p 5432; then
    echo "ERROR: PostgreSQL is still not running on port 5432. Please start it manually and try again."
    echo "--- Diagnostics ---"
    echo "which postgres: $(which postgres)"
    echo "which psql: $(which psql)"
    echo "lsof -i :5432 output:"; lsof -i :5432 || echo "No process on 5432"
    echo "brew services list (if Homebrew present):"; command -v brew >/dev/null 2>&1 && brew services list
    echo "If you use Homebrew, try: brew services start postgresql or brew services start postgresql@15"
    echo "If you use Postgres.app, open the app and ensure the server is running."
    echo "If you need to install Postgres: brew install postgresql@15 or download Postgres.app."
    echo "If another process is using 5432, kill it: lsof -ti :5432 | xargs kill -9"
    echo "If you see data directory errors, check permissions in /usr/local/var/postgres or /opt/homebrew/var/postgres."
    exit 1
  fi
else
  echo "PostgreSQL is already running on port 5432."
fi

# Activate Python virtual environment
source .venv/bin/activate

# Check if port 9100 is free, if not, kill the process using it
if lsof -i :9100 >/dev/null 2>&1; then
  PID_TO_KILL=$(lsof -ti :9100)
  echo "Port 9100 is already in use by PID $PID_TO_KILL. Killing it..."
  kill -9 $PID_TO_KILL
  sleep 1
fi

# Start backend (FastAPI) on port 9100, log output to backend.log for error inspection
echo "" > backend.log  # Clear existing log
(uvicorn backend.main:app --reload --port 9100 --log-level debug 2>&1 | tee -a backend.log) &
BACKEND_PID=$!
echo "Backend running on http://127.0.0.1:9100 (PID $BACKEND_PID), logging to backend.log"

# Start frontend (Next.js) on port 3000, log output to frontend.log for error inspection
cd frontend
echo "" > ../frontend.log  # Clear existing log
(npm run dev -- --port 3000 2>&1 | tee -a ../frontend.log) &
FRONTEND_PID=$!
echo "Frontend running on http://localhost:3000 (PID $FRONTEND_PID), logging to frontend.log"
cd ..

# Determine Postgres user (default to current user if 'postgres' does not exist)
PGUSER="postgres"
if ! psql -U postgres -lqt >/dev/null 2>&1; then
  PGUSER="$(whoami)"
  echo "Role 'postgres' does not exist. Using Postgres user: $PGUSER"
fi

# Check if the 'insightforge' database exists, create if not
if psql -U "$PGUSER" -lqt | cut -d \| -f 1 | grep -qw insightforge; then
  echo "Database 'insightforge' already exists."
else
  echo "Database 'insightforge' does not exist. Creating it..."
  createdb -U "$PGUSER" insightforge
  if [ $? -eq 0 ]; then
    echo "Database 'insightforge' created successfully."
  else
    echo "ERROR: Failed to create database 'insightforge'. Please check your Postgres user permissions."
    exit 1
  fi
fi

# Run Alembic migrations to ensure all tables exist
cd backend
../.venv/bin/alembic upgrade head
cd ..

# Wait for both processes
wait $BACKEND_PID $FRONTEND_PID
