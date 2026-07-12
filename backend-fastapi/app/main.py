from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database.init_db import init_db
from app.routers import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Last Mile Delivery Benchmark",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(api_router, prefix="/api/v1")

# python -m uvicorn app.main:app --reload