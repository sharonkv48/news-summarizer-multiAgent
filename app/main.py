# FastAPI app entry point
import os
import logging
from datetime import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from .core.config import settings
from .core.clients import azure_clients
from .core.graph import news_digest_graph
# from .core.graph_simple import simple_news_digest_graph as news_digest_graph

from .utils.logger import logger
from .web.routes import router as api_router
from .services.cache import cache_manager

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    # Startup
    logger.info("[STARTINGGG] Starting News Digest API")
    
    # Validate critical dependencies
    try:
        settings.validate_azure_config()
        logger.info(" Azure configuration validated successfully")
    except Exception as e:
        logger.error(f"❌ Azure configuration validation failed: {e}")
        raise
    
    # UPDATED: Validate email configuration (warning only)
    try:
        settings.validate_email_config()
        logger.info(" Email configuration validated successfully")
    except Exception as e:
        logger.warning(f"⚠️ Email configuration issue: {e}")
    
    # Initialize cache
    try:
        await cache_manager.initialize()
        logger.info(" Cache initialized successfully")
    except Exception as e:
        logger.error(f" Cache initialization failed: {e}")
        # Don't raise here, let the app start but log the error
    
    yield  # Application runs here
    
    # Shutdown
    logger.info(" Shutting down News Digest API")
    await cache_manager.close()

# Create FastAPI application
app = FastAPI(
    title="Multi-Agent News Digest API",
    description="AI-powered news aggregation and analysis pipeline",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global exception handlers
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    logger.warning(f"HTTP error {exc.status_code}: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": exc.detail, "success": False}
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    logger.warning(f"Validation error: {exc.errors()}")
    return JSONResponse(
        status_code=422,
        content={"error": "Invalid request parameters", "details": exc.errors(), "success": False}
    )

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "success": False}
    )

# Health check endpoint
@app.get("/health")
async def health_check():
    """Comprehensive health check endpoint"""
    health_status = {
        "status": "healthy",
        "version": "1.0.0",
        "dependencies": {}
    }
    
    # Check Azure OpenAI connectivity
    try:
        azure_health = await azure_clients.health_check()
        health_status["dependencies"]["azure_openai"] = azure_health
        
        # Test bias analysis availability based on GPT-4 health
        if azure_health.get("gpt4", False):
            health_status["dependencies"]["bias_analysis"] = "healthy"
        else:
            health_status["dependencies"]["bias_analysis"] = "unavailable (GPT-4 down)"
            
        if not all(azure_health.values()):
            health_status["status"] = "degraded"
            health_status["dependencies"]["azure_openai"]["overall"] = "degraded"
        else:
            health_status["dependencies"]["azure_openai"]["overall"] = "healthy"
            
    except Exception as e:
        health_status["dependencies"]["azure_openai"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # Check cache status
    try:
        cache_status = await cache_manager.get_status()
        health_status["dependencies"]["cache"] = cache_status
        if cache_status.get("status") != "healthy":
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["dependencies"]["cache"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    # UPDATED: Check email configuration status
    try:
        email_enabled = settings.is_email_enabled()
        health_status["dependencies"]["email"] = {
            "enabled": email_enabled,
            "status": "healthy" if email_enabled else "disabled (missing configuration)"
        }
        if not email_enabled:
            health_status["status"] = "degraded"
    except Exception as e:
        health_status["dependencies"]["email"] = f"unhealthy: {str(e)}"
        health_status["status"] = "degraded"
    
    return health_status

@app.get("/")
async def root():
    """Root endpoint with API information"""
    return {
        "message": "Multi-Agent News Digest API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }

# Include API routes
app.include_router(api_router, prefix="/api/v1")

# Add digest generation endpoint directly to main router
@app.post("/api/v1/generate-digest")
async def generate_digest(request: dict):
    """Generate a news digest with the specified parameters"""
    try:
        # Extract parameters from request
        categories = request.get("categories", [])
        max_articles = request.get("max_articles", 10)
        user_preferences = request.get("user_preferences", {})
        
        logger.info(f"Received digest request for categories: {categories}")
        
        # Validate categories
        valid_categories = ["technology", "business", "politics", "science", "health", "sports", "entertainment"]
        invalid_categories = [cat for cat in categories if cat not in valid_categories]
        
        if invalid_categories:
            raise HTTPException(
                status_code=400, 
                detail=f"Invalid categories: {invalid_categories}. Valid categories: {valid_categories}"
            )
        
        # Prepare initial state for LangGraph
        initial_state = {
            "categories": categories,
            "max_articles": max_articles,
            "user_preferences": user_preferences,
            "digest_id": f"digest_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        }
        
        # Run the graph (in background task for production)
        final_state = await news_digest_graph.run(initial_state)
        
        return {
            "digest_id": final_state.get("digest_id", initial_state["digest_id"]),
            "status": "completed",
            "message": "Digest generation completed successfully",
            "estimated_time": final_state.get("final_output", {}).get("workflow_duration", 0),
            "websocket_url": f"/api/v1/ws/digest-progress/{initial_state['digest_id']}"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error generating digest: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to generate digest")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,  # Disable in production
        log_level=settings.LOG_LEVEL.lower()
    )