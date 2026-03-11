"""
DataDetective — FastAPI Backend
Entry point: starts the app, configures CORS, and includes routers.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import upload

app = FastAPI(
    title="DataDetective API",
    description="Automated Exploratory Data Analysis backend",
    version="1.0.0",
)

# Allow requests from the Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api")


@app.get("/")
def root():
    return {"message": "DataDetective API is running 🚀"}
