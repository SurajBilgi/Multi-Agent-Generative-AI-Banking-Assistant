"""
FastAPI Application for Multi-Agent Banking Assistant
High-Performance, Scalable API with Advanced System Design

Features:
- Async/await for all operations
- Connection pooling for database
- Redis caching for performance
- Rate limiting and request throttling
- Comprehensive error handling
- Request/response validation
- Health checks and monitoring
- Security middleware
"""

import asyncio
import time
import logging
from typing import Dict, Any, Optional, List
from contextlib import asynccontextmanager

import uvicorn
from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.security import HTTPBearer
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
import redis.asyncio as redis
from sqlalchemy.ext.asyncio import AsyncSession

from api.models import *
from api.database import DatabaseManager
from api.cache import CacheManager
from api.agents import AsyncAgentManager
from api.middleware import SecurityMiddleware, LoggingMiddleware
from api.monitoring import MetricsCollector, HealthChecker
from config import API_CONFIG, DATABASE_CONFIG

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("logs/api.log"), logging.StreamHandler()],
)
logger = logging.getLogger(__name__)

# Rate limiting setup
limiter = Limiter(key_func=get_remote_address)

# Global managers
db_manager: Optional[DatabaseManager] = None
cache_manager: Optional[CacheManager] = None
agent_manager: Optional[AsyncAgentManager] = None
metrics_collector: Optional[MetricsCollector] = None
health_checker: Optional[HealthChecker] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    global db_manager, cache_manager, agent_manager, metrics_collector, health_checker

    logger.info("🚀 Starting Multi-Agent Banking Assistant API...")

    try:
        # Initialize database manager
        db_manager = DatabaseManager(DATABASE_CONFIG)
        await db_manager.initialize()
        logger.info("✅ Database manager initialized")

        # Initialize cache manager
        cache_manager = CacheManager()
        await cache_manager.initialize()
        logger.info("✅ Cache manager initialized")

        # Initialize agent manager
        agent_manager = AsyncAgentManager(db_manager, cache_manager)
        await agent_manager.initialize()
        logger.info("✅ Agent manager initialized")

        # Initialize monitoring
        metrics_collector = MetricsCollector()
        health_checker = HealthChecker(db_manager, cache_manager, agent_manager)
        logger.info("✅ Monitoring initialized")

        logger.info("🎉 All systems ready!")

    except Exception as e:
        logger.error(f"❌ Startup failed: {str(e)}")
        raise

    yield

    # Cleanup
    logger.info("🔄 Shutting down...")
    if agent_manager:
        await agent_manager.cleanup()
    if cache_manager:
        await cache_manager.cleanup()
    if db_manager:
        await db_manager.cleanup()
    logger.info("✅ Shutdown complete")


# Create FastAPI app
app = FastAPI(
    title="Multi-Agent Banking Assistant API",
    description="High-performance API for intelligent banking assistance with multi-agent architecture",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
    openapi_tags=[
        {"name": "query", "description": "Main query processing endpoints"},
        {"name": "eligibility", "description": "Credit card eligibility operations"},
        {"name": "database", "description": "Database query operations"},
        {"name": "knowledge", "description": "Knowledge base operations"},
        {"name": "data", "description": "Data management operations"},
        {"name": "system", "description": "System health and monitoring"},
    ],
)

# Add middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_middleware(TrustedHostMiddleware, allowed_hosts=["*"])
app.add_middleware(SecurityMiddleware)
app.add_middleware(LoggingMiddleware)

# Rate limiting
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

# Security
security = HTTPBearer(auto_error=False)


# Dependency injection
async def get_db() -> AsyncSession:
    """Get database session"""
    if not db_manager:
        raise HTTPException(status_code=503, detail="Database not available")
    return await db_manager.get_session()


async def get_cache():
    """Get cache manager"""
    if not cache_manager:
        raise HTTPException(status_code=503, detail="Cache not available")
    return cache_manager


async def get_agents():
    """Get agent manager"""
    if not agent_manager:
        raise HTTPException(status_code=503, detail="Agents not available")
    return agent_manager


async def get_metrics():
    """Get metrics collector"""
    if not metrics_collector:
        raise HTTPException(status_code=503, detail="Metrics not available")
    return metrics_collector


# Health check endpoints
@app.get("/health", tags=["system"])
async def health_check():
    """Basic health check"""
    return {"status": "healthy", "timestamp": time.time()}


@app.get("/system-status", response_model=SystemStatusResponse, tags=["system"])
async def system_status():
    """Comprehensive system status"""
    if not health_checker:
        raise HTTPException(status_code=503, detail="Health checker not available")

    try:
        status = await health_checker.get_full_status()
        return SystemStatusResponse(**status)
    except Exception as e:
        logger.error(f"System status error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get system status")


# Main query endpoint
@app.post("/query", response_model=QueryResponse, tags=["query"])
@limiter.limit("30/minute")
async def process_query(
    request: Request,
    query_request: QueryRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Process natural language queries using multi-agent system

    This endpoint routes queries to appropriate agents (Database or RAG)
    and returns comprehensive responses with caching for performance.
    """
    start_time = time.time()

    try:
        # Log request
        logger.info(f"Processing query: {query_request.query[:100]}...")

        # Check cache first
        cache_key = f"query:{hash(query_request.query + str(query_request.user_email))}"
        cached_result = await cache.get(cache_key)

        if cached_result:
            logger.info("Returning cached result")
            # Update metrics in background
            background_tasks.add_task(
                metrics.record_request, "query", time.time() - start_time, "cache_hit"
            )
            return QueryResponse(**cached_result)

        # Process query through agents
        user_context = (
            {"email": query_request.user_email} if query_request.user_email else {}
        )

        result = await agents.process_query(query_request.query, user_context)

        # Cache successful results
        if result.get("success", False):
            await cache.set(cache_key, result, expire=300)  # 5 minutes

        # Record metrics
        background_tasks.add_task(
            metrics.record_request,
            "query",
            time.time() - start_time,
            "success" if result.get("success") else "error",
        )

        return QueryResponse(**result)

    except Exception as e:
        logger.error(f"Query processing error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "query", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Query processing failed")


# Eligibility endpoint
@app.post("/eligibility", response_model=EligibilityResponse, tags=["eligibility"])
@limiter.limit("20/minute")
async def check_eligibility(
    request: Request,
    eligibility_request: EligibilityRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Check credit card eligibility for a user

    Returns detailed eligibility information including recommended card type,
    user profile data, and eligibility explanation.
    """
    start_time = time.time()

    try:
        # Check cache
        cache_key = f"eligibility:{eligibility_request.user_email}"
        cached_result = await cache.get(cache_key)

        if cached_result:
            background_tasks.add_task(
                metrics.record_request,
                "eligibility",
                time.time() - start_time,
                "cache_hit",
            )
            return EligibilityResponse(**cached_result)

        # Get eligibility from agents
        result = await agents.get_user_eligibility(eligibility_request.user_email)

        # Cache result
        if result.get("success", False):
            await cache.set(cache_key, result, expire=600)  # 10 minutes

        background_tasks.add_task(
            metrics.record_request,
            "eligibility",
            time.time() - start_time,
            "success" if result.get("success") else "error",
        )

        return EligibilityResponse(**result)

    except Exception as e:
        logger.error(f"Eligibility check error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "eligibility", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Eligibility check failed")


# Database query endpoint
@app.post("/db-query", response_model=DatabaseQueryResponse, tags=["database"])
@limiter.limit("25/minute")
async def database_query(
    request: Request,
    db_request: DatabaseQueryRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Execute database queries with natural language processing

    Supports both direct SQL queries and natural language queries
    that are converted to SQL automatically.
    """
    start_time = time.time()

    try:
        # For direct SQL queries, validate and execute
        if db_request.is_direct_sql:
            result = await agents.execute_direct_sql(db_request.query)
        else:
            # Natural language to SQL conversion
            user_context = (
                {"email": db_request.user_email} if db_request.user_email else {}
            )
            result = await agents.process_database_query(db_request.query, user_context)

        background_tasks.add_task(
            metrics.record_request,
            "database",
            time.time() - start_time,
            "success" if result.get("success") else "error",
        )

        return DatabaseQueryResponse(**result)

    except Exception as e:
        logger.error(f"Database query error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "database", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Database query failed")


# Knowledge base query endpoint
@app.post("/rag-query", response_model=RAGQueryResponse, tags=["knowledge"])
@limiter.limit("40/minute")
async def rag_query(
    request: Request,
    rag_request: RAGQueryRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Query the knowledge base using RAG (Retrieval-Augmented Generation)

    Searches through banking policies, credit card information,
    and FAQs to provide accurate answers.
    """
    start_time = time.time()

    try:
        # Check cache
        cache_key = f"rag:{hash(rag_request.query)}"
        cached_result = await cache.get(cache_key)

        if cached_result:
            background_tasks.add_task(
                metrics.record_request, "rag", time.time() - start_time, "cache_hit"
            )
            return RAGQueryResponse(**cached_result)

        # Process RAG query
        result = await agents.search_knowledge_base(rag_request.query)

        # Cache successful results
        if result.get("success", False):
            await cache.set(cache_key, result, expire=1800)  # 30 minutes

        background_tasks.add_task(
            metrics.record_request,
            "rag",
            time.time() - start_time,
            "success" if result.get("success") else "error",
        )

        return RAGQueryResponse(**result)

    except Exception as e:
        logger.error(f"RAG query error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "rag", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Knowledge base query failed")


# Card information endpoint
@app.post("/card-info", response_model=CardInfoResponse, tags=["knowledge"])
@limiter.limit("50/minute")
async def get_card_info(
    request: Request,
    card_request: CardInfoRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Get detailed information about credit card types

    Returns comprehensive information about card benefits,
    features, requirements, and fees.
    """
    start_time = time.time()

    try:
        # Check cache
        cache_key = f"card_info:{card_request.card_type.lower()}"
        cached_result = await cache.get(cache_key)

        if cached_result:
            background_tasks.add_task(
                metrics.record_request,
                "card_info",
                time.time() - start_time,
                "cache_hit",
            )
            return CardInfoResponse(**cached_result)

        # Get card information
        result = await agents.get_card_info(card_request.card_type)

        # Cache result for longer (card info doesn't change often)
        if result.get("success", False):
            await cache.set(cache_key, result, expire=3600)  # 1 hour

        background_tasks.add_task(
            metrics.record_request,
            "card_info",
            time.time() - start_time,
            "success" if result.get("success") else "error",
        )

        return CardInfoResponse(**result)

    except Exception as e:
        logger.error(f"Card info error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "card_info", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Card information retrieval failed")


# Data management endpoint
@app.post("/data-management", response_model=DataManagementResponse, tags=["data"])
@limiter.limit("15/minute")
async def data_management(
    request: Request,
    data_request: DataManagementRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Secure data management operations

    Supports inserting new users, updating profiles, and adding transactions
    with proper validation and security checks.
    """
    start_time = time.time()

    try:
        # Process data management operation
        result = await agents.handle_data_management(
            data_request.operation, data_request.data
        )

        # Invalidate relevant caches
        if result.get("success", False):
            await cache.invalidate_pattern(f"*{data_request.data.get('email', '')}*")

        background_tasks.add_task(
            metrics.record_request,
            "data_management",
            time.time() - start_time,
            "success" if result.get("success") else "error",
        )

        return DataManagementResponse(**result)

    except Exception as e:
        logger.error(f"Data management error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "data_management", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Data management operation failed")


# Batch operations endpoint
@app.post("/batch-query", response_model=BatchQueryResponse, tags=["query"])
@limiter.limit("5/minute")
async def batch_query(
    request: Request,
    batch_request: BatchQueryRequest,
    background_tasks: BackgroundTasks,
    agents=Depends(get_agents),
    cache=Depends(get_cache),
    metrics=Depends(get_metrics),
):
    """
    Process multiple queries in a single request for efficiency

    Useful for dashboard loading or bulk operations.
    Limited to prevent abuse.
    """
    start_time = time.time()

    try:
        if len(batch_request.queries) > 10:
            raise HTTPException(status_code=400, detail="Maximum 10 queries per batch")

        results = []
        tasks = []

        # Process queries concurrently
        for query_req in batch_request.queries:
            user_context = (
                {"email": query_req.user_email} if query_req.user_email else {}
            )
            task = agents.process_query(query_req.query, user_context)
            tasks.append(task)

        # Wait for all queries to complete
        query_results = await asyncio.gather(*tasks, return_exceptions=True)

        # Format results
        for i, result in enumerate(query_results):
            if isinstance(result, Exception):
                results.append(
                    {"success": False, "error": str(result), "query_index": i}
                )
            else:
                results.append({**result, "query_index": i})

        background_tasks.add_task(
            metrics.record_request, "batch_query", time.time() - start_time, "success"
        )

        return BatchQueryResponse(
            success=True,
            results=results,
            total_queries=len(batch_request.queries),
            processing_time=time.time() - start_time,
        )

    except Exception as e:
        logger.error(f"Batch query error: {str(e)}")
        background_tasks.add_task(
            metrics.record_request, "batch_query", time.time() - start_time, "error"
        )
        raise HTTPException(status_code=500, detail="Batch query processing failed")


# Metrics endpoint
@app.get("/metrics", response_model=MetricsResponse, tags=["system"])
async def get_metrics(metrics=Depends(get_metrics)):
    """Get API performance metrics"""
    try:
        data = await metrics.get_metrics()
        return MetricsResponse(**data)
    except Exception as e:
        logger.error(f"Metrics error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to get metrics")


# WebSocket endpoint for real-time queries (optional)
@app.websocket("/ws/query")
async def websocket_query(websocket):
    """WebSocket endpoint for real-time query processing"""
    await websocket.accept()

    try:
        while True:
            # Receive query
            data = await websocket.receive_json()

            # Process query
            if agent_manager:
                result = await agent_manager.process_query(
                    data.get("query", ""), data.get("user_context", {})
                )

                # Send response
                await websocket.send_json(result)
            else:
                await websocket.send_json(
                    {"success": False, "error": "Agents not available"}
                )

    except Exception as e:
        logger.error(f"WebSocket error: {str(e)}")
    finally:
        await websocket.close()


if __name__ == "__main__":
    uvicorn.run(
        "api.main:app",
        host=API_CONFIG["host"],
        port=API_CONFIG["port"],
        reload=API_CONFIG.get("debug", False),
        workers=1,  # Use 1 worker for development, increase for production
        log_config={
            "version": 1,
            "disable_existing_loggers": False,
            "formatters": {
                "default": {
                    "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                },
            },
            "handlers": {
                "default": {
                    "formatter": "default",
                    "class": "logging.StreamHandler",
                    "stream": "ext://sys.stdout",
                },
            },
            "root": {
                "level": "INFO",
                "handlers": ["default"],
            },
        },
    )
