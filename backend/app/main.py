"""
AI Model Integrity Verifier - FastAPI Entrypoint.
Production-grade gateway connecting MLOps infrastructure with decentralized ledger.
"""

from __future__ import annotations
import time
import logging
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.config import settings
from app.core.blockchain import BlockchainService
from app.api.routes import router as api_router

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("model_integrity_verifier")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan context manager."""
    logger.info("Initializing AI Model Integrity Gatekeeper Service...")
    try:
        blockchain_service = BlockchainService.get_instance()
        if blockchain_service.is_connected():
            logger.info(
                f" Connected to Ethereum Node ({settings.RPC_URL}) | "
                f"Chain ID: {blockchain_service.get_chain_id()} | "
                f"Contract: {blockchain_service.contract_address}"
            )
        else:
            logger.warning(f" Unable to connect to Ethereum Node at {settings.RPC_URL}")
    except Exception as e:
        logger.error(f" Failed initializing blockchain connection: {str(e)}")

    yield

    logger.info("Shutting down AI Model Integrity Gatekeeper Service.")


app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.API_VERSION,
    description="""
## AI Model Integrity Verifier & Security Gateway

Secures machine learning supply chains against **model poisoning, tampering, and unauthorized weight modifications**.

### Core Architecture:
1. **O(1) Streaming SHA-256 Hashing:** Reads model weights in 4MB chunks with zero RAM bloat.
2. **Immutable Blockchain Registry:** Powered by a local Solidity smart contract on Hardhat.
3. **Zero-Trust Gatekeeper:** Automatically validates pre-load checksums and halts compromised deployments.
    """,
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_process_time_header(request: Request, call_next):
    """Tracks and injects request execution duration in response headers."""
    start_time = time.perf_counter()
    response = await call_next(request)
    process_time = time.perf_counter() - start_time
    response.headers["X-Process-Time"] = f"{process_time:.4f}s"
    return response


# Include Routes at versioned prefix
app.include_router(api_router, prefix=settings.API_V1_STR, tags=["Model Integrity Gateway (v1)"])
app.include_router(api_router, tags=["Model Integrity Gateway"])

# Mount Frontend Static Dashboard
frontend_dir = Path(__file__).parent.parent.parent / "frontend"
if frontend_dir.exists():
    from fastapi.staticfiles import StaticFiles
    app.mount("/", StaticFiles(directory=str(frontend_dir), html=True), name="frontend")
else:
    @app.get("/", include_in_schema=False)
    async def root():
        return {
            "service": settings.PROJECT_NAME,
            "version": settings.API_VERSION,
            "status": "OPERATIONAL",
            "docs_url": "/docs",
            "health_url": "/health",
        }
