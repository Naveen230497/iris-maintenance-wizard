import os
os.environ["ANONYMIZED_TELEMETRY"] = "False"

from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from .config import settings
import asyncio
from contextlib import asynccontextmanager
from .utils.database import init_db

from .routers.chat import router as chat_router
from .routers.equipment import router as equipment_router
from .routers.alerts import router as alerts_router
from .routers.websocket import router as websocket_router, manager
from .routers.reports import router as reports_router
from .routers.ingest import router as ingest_router
from .iot_simulator.simulator import simulator
from .data.generate_synthetic import main as seed_db
import os
import logging
import time

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
)
logger = logging.getLogger("iris")

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    
    # Auto-seed the database if equipment table is empty
    from .utils.database import get_db
    with get_db() as conn:
        count = conn.execute("SELECT COUNT(*) FROM equipment").fetchone()[0]
    if count == 0:
        logger.info("Database is empty. Auto-seeding synthetic data...")
        seed_db()
    
    # Toggle: set IRIS_MODE=realtime to disable simulator and use real sensor data
    mode = os.environ.get("IRIS_MODE", "simulation").lower()
    sim_task = None
    
    if mode == "simulation":
        logger.info("🔧 IRIS Mode: SIMULATION — IoT simulator is generating synthetic data")
        simulator.ws = manager
        sim_task = asyncio.create_task(simulator.start())
    else:
        logger.info("🏭 IRIS Mode: REAL-TIME — Awaiting real sensor data via POST /api/v1/ingest/reading")
    
    yield
    
    if sim_task:
        sim_task.cancel()
        try:
            await sim_task
        except asyncio.CancelledError:
            pass

app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    lifespan=lifespan
)


# Fix CORS: Allow all origins for hackathon demo
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Authentication and Logging Middleware
@app.middleware("http")
async def auth_and_log_middleware(request: Request, call_next):
    start_time = time.time()
    
    # Simple Auth check (skip for OPTIONS, health, docs, websockets)
    if request.method != "OPTIONS" and not request.url.path.startswith(("/health", "/docs", "/openapi.json", settings.API_V1_STR + "/ws")):
        # For demo purposes, we will allow local requests even without token to avoid breaking UI immediately,
        # but in production this should strictly check the token.
        auth_header = request.headers.get("Authorization")
        if not auth_header:
            return JSONResponse(status_code=401, content={"detail": "Missing Authorization Header"})
            
        if auth_header and auth_header != f"Bearer {settings.API_SECRET_KEY}":
            return JSONResponse(status_code=403, content={"detail": "Invalid Token"})

    response = await call_next(request)
    
    process_time = time.time() - start_time
    logger.info(f"{request.method} {request.url.path} - {response.status_code} - {process_time:.3f}s")
    
    return response

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled Exception on {request.method} {request.url.path}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected internal server error occurred.", "type": type(exc).__name__}
    )

app.include_router(chat_router, prefix=settings.API_V1_STR + "/chat")
app.include_router(equipment_router, prefix=settings.API_V1_STR + "/equipment")
app.include_router(alerts_router, prefix=settings.API_V1_STR + "/alerts")
app.include_router(reports_router, prefix=settings.API_V1_STR + "/reports")
app.include_router(ingest_router, prefix=settings.API_V1_STR + "/ingest")
app.include_router(websocket_router, prefix=settings.API_V1_STR + "/ws")

@app.get("/")
def root():
    return {"message": "Welcome to IRIS API - Intelligent Reliability & Insight System"}

@app.get("/health")
def health_check():
    return {"status": "healthy"}
