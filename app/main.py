from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.routes import prompt_routes, compiler_routes

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Prompt Compiler API",
    description="Advanced NLP engine for parsing, clarifying, optimizing, and evaluating AI prompts",
    version="2.0.0"
)

# Add CORS middleware for development
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include prompt routes
app.include_router(prompt_routes.router)

# Include compiler routes
app.include_router(compiler_routes.router)


@app.get("/")
def root():
    """Root endpoint with API info."""
    return {
        "message": "Prompt Compiler API Running",
        "version": "2.0.0",
        "docs": "/docs",
        "modules": {
            "parser": "Parse and analyze prompts",
            "clarifier": "Identify gaps and suggest options",
            "optimizer": "Create optimized versions for different LLMs",
            "quality_estimator": "Score and compare prompts",
            "compiler": "End-to-end prompt optimization"
        },
        "main_endpoints": {
            "parse": "POST /api/prompts/parse",
            "clarify": "POST /api/compiler/clarify",
            "optimize": "POST /api/compiler/optimize",
            "check_quality": "POST /api/compiler/check-quality",
            "compile": "POST /api/compiler/compile (RECOMMENDED: Full pipeline)",
        }
    }


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("🚀 Starting Prompt Compiler API v2.0.0...")
    try:
        from app.services.prompt_service import get_parser
        from app.routes.compiler_routes import get_clarifier, get_optimizer, get_quality_estimator
        
        parser = get_parser()
        clarifier = get_clarifier()
        optimizer = get_optimizer()
        quality = get_quality_estimator()
        
        logger.info("✓ Prompt Parser initialized")
        logger.info("✓ Clarifier Engine ready")
        logger.info("✓ Optimizer Engine ready")
        logger.info("✓ Quality Estimator ready")
        logger.info("✓ All systems operational!")
    except Exception as e:
        logger.error(f"Failed to initialize services: {e}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Shutting down Prompt Compiler API...")
