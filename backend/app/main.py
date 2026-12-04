import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes import router

# CORS origins: comma-separated list from env var
# Default allows local Vite dev server
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:5173")
if not CORS_ORIGINS:
    raise RuntimeError("CORS_ORIGINS environment variable is required in production.")

app = FastAPI(title="Financial Metrics API")
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["GET", "POST"],      # Only methods used by frontend
    allow_headers=["Content-Type"],     # Only headers needed
)
app.include_router(router)
