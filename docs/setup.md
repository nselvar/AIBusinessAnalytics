# InsightForge Setup Guide

## Backend
1. Create and activate Python virtual environment
2. Install dependencies: `pip install -r backend/requirements.txt`
3. Set up PostgreSQL and update connection string in `backend/alembic.ini`
4. Run Alembic migrations: `alembic upgrade head`
5. Start FastAPI: `uvicorn backend.main:app --reload`

## Frontend
1. `cd frontend`
2. Install dependencies: `npm install` (if using Next.js)
3. Start dev server: `npm run dev`

## Environment Variables
- `OPENAI_API_KEY` for embedding
- `DATABASE_URL` for custom DB connection

