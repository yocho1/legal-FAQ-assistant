#!/usr/bin/env python3
"""
FastAPI application - Legal FAQ inference API with JWT auth and compliance.

Routes:
- POST /api/v1/query - Query the legal FAQ assistant
- GET /api/v1/health - Health check
- POST /api/v1/batch - Batch queries
- POST /api/v1/feedback - Submit feedback
- GET /api/v1/models - List available models
- GET /api/v1/docs - API documentation (Swagger)

Usage:
    uvicorn src.api.main:app --host 0.0.0.0 --port 8000
"""

import logging
import os
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Optional

import jwt
from fastapi import FastAPI, HTTPException, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from pythonjsonlogger import jsonlogger

from src.api.schemas import (
    BatchQueryRequest,
    BatchQueryResponse,
    ErrorResponse,
    FeedbackRequest,
    FeedbackResponse,
    HealthResponse,
    QueryRequest,
    QueryResponse,
)
from src.inference.compliance_layer import (
    ComplianceValidator,
    ConfidenceScorer,
    DisclaimerInjector,
    LegalDomain,
)
from src.inference.secure_inference import InferenceConfig, LoRAInference

# Configure logging
def configure_logging(log_level: str = "INFO") -> logging.Logger:
    """Configure JSON logging to stdout with request correlation."""

    handler = logging.StreamHandler()
    formatter = jsonlogger.JsonFormatter(
        "%(asctime)s %(name)s %(levelname)s %(message)s %(request_id)s"
    )
    handler.setFormatter(formatter)

    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(log_level.upper())

    return logging.getLogger(__name__)


logger = configure_logging(os.getenv("LOG_LEVEL", "INFO"))

# Global state
inference_engine: Optional[LoRAInference] = None
start_time = datetime.now(timezone.utc)


# Prometheus metrics
REQUEST_COUNT = Counter(
    "legalfaq_requests_total",
    "Total HTTP requests",
    ["method", "path", "status"],
)

REQUEST_LATENCY = Histogram(
    "legalfaq_request_latency_seconds",
    "Request latency in seconds",
    ["method", "path", "status"],
    buckets=(0.05, 0.1, 0.2, 0.3, 0.5, 1, 2, 5, 10),
)

INFERENCE_LATENCY = Histogram(
    "legalfaq_inference_latency_seconds",
    "Inference latency in seconds",
    ["model_version"],
    buckets=(0.1, 0.2, 0.5, 1, 2, 4, 8, 16),
)

COMPLIANCE_SCORE = Histogram(
    "legalfaq_compliance_score",
    "Compliance confidence scores",
    ["domain"],
    buckets=(0.1, 0.25, 0.5, 0.65, 0.8, 0.9, 1.0),
)

COMPLIANCE_WARNINGS = Counter(
    "legalfaq_compliance_warnings_total",
    "Compliance warnings emitted",
    ["domain"],
)


# Configuration
class Config:
    """API configuration."""

    JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-in-production")
    JWT_ALGORITHM = "HS256"
    JWT_EXPIRY_HOURS = int(os.getenv("JWT_EXPIRY_HOURS", "24"))

    CHECKPOINT_PATH = os.getenv(
        "MODEL_PATH", "./checkpoints/legal-v1.0"
    )
    MAX_BATCH_SIZE = int(os.getenv("MAX_BATCH_SIZE", "10"))
    MAX_QUERY_LENGTH = int(os.getenv("MAX_QUERY_LENGTH", "500"))

    # CORS
    CORS_ORIGINS = os.getenv("CORS_ORIGINS", "*").split(",")

    # Rate limiting
    RATE_LIMIT_ENABLED = os.getenv("RATE_LIMIT_ENABLED", "true").lower() == "true"


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan context manager for startup/shutdown."""
    global inference_engine

    # Startup
    logger.info("Starting API server...")
    try:
        inference_engine = LoRAInference(
            InferenceConfig(checkpoint_path=Config.CHECKPOINT_PATH)
        )
        inference_engine.load_model()
        logger.info("Model loaded successfully")
    except Exception as e:
        logger.error(f"Failed to load model: {e}")
        inference_engine = None

    yield

    # Shutdown
    logger.info("Shutting down API server...")
    if inference_engine:
        inference_engine.unload_model()


# Create FastAPI app
app = FastAPI(
    title="Legal FAQ Assistant API",
    description="Enterprise-grade legal FAQ with secure inference and compliance",
    version="1.0.0",
    lifespan=lifespan,
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=Config.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request/metrics middleware
@app.middleware("http")
async def metrics_middleware(request: Request, call_next):
    """Attach request_id, record latency, and emit Prometheus metrics."""

    request_id = request.headers.get("x-request-id", str(uuid.uuid4()))
    request.state.request_id = request_id

    start = time.perf_counter()
    try:
        response = await call_next(request)
    except Exception:
        # Record failure
        duration = time.perf_counter() - start
        REQUEST_COUNT.labels(request.method, request.url.path, "500").inc()
        REQUEST_LATENCY.labels(request.method, request.url.path, "500").observe(duration)
        logger.exception("request failed", extra={"request_id": request_id})
        raise

    duration = time.perf_counter() - start
    status_code = response.status_code
    REQUEST_COUNT.labels(request.method, request.url.path, str(status_code)).inc()
    REQUEST_LATENCY.labels(request.method, request.url.path, str(status_code)).observe(duration)

    # Add request ID header for correlation
    response.headers["x-request-id"] = request_id

    return response


# Authentication
def verify_jwt_token(token: Optional[str] = None) -> dict:
    """Verify JWT token.

    Args:
        token: JWT token string

    Returns:
        Token payload

    Raises:
        HTTPException: If token invalid or expired
    """
    # Allow unauthenticated access for health check
    if token is None:
        return {"user_id": "anonymous", "scopes": []}

    try:
        # In production, use bearer token from Authorization header
        payload = jwt.decode(
            token, Config.JWT_SECRET, algorithms=[Config.JWT_ALGORITHM]
        )
        return payload
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token expired",
        )
    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        )


# Routes
@app.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Check API and model health.

    Returns:
        HealthResponse with status information
    """
    import torch

    if inference_engine is None:
        return HealthResponse(
            status="error",
            model_loaded=False,
            gpu_available=torch.cuda.is_available(),
            model_version="unknown",
            uptime_seconds=(
                datetime.now(timezone.utc) - start_time
            ).total_seconds(),
        )

    return HealthResponse(
        status="ok",
        model_loaded=True,
        gpu_available=torch.cuda.is_available(),
        model_version=inference_engine.model_version,
        uptime_seconds=(
            datetime.now(timezone.utc) - start_time
        ).total_seconds(),
    )


@app.get("/metrics")
async def metrics() -> Response:
    """Expose Prometheus metrics."""

    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.post("/api/v1/query", response_model=QueryResponse)
async def query_legal_faq(
    request: QueryRequest,
    http_request: Request,
    token: Optional[str] = None,
) -> QueryResponse:
    """Query the legal FAQ assistant.

    Args:
        request: QueryRequest with query and parameters
        token: Optional JWT token

    Returns:
        QueryResponse with answer and compliance info

    Raises:
        HTTPException: If model not loaded or other errors
    """
    if inference_engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded. Check /health",
        )

    try:
        # Verify authentication
        user_info = verify_jwt_token(token)
        req_id = getattr(http_request.state, "request_id", str(uuid.uuid4()))

        # Generate response
        logger.info(
            "processing query",
            extra={
                "request_id": req_id,
                "user_id": user_info.get("user_id", "anonymous"),
            },
        )

        infer_start = time.perf_counter()

        response = inference_engine.generate(
            query=request.query,
            context=request.context,
            max_new_tokens=request.max_tokens,
            temperature=request.temperature,
        )

        infer_duration = time.perf_counter() - infer_start
        INFERENCE_LATENCY.labels(inference_engine.model_version).observe(
            infer_duration
        )

        # Validate compliance
        validator = ComplianceValidator()
        compliance = validator.validate_response(
            text=response.generated_text,
        )

        # Score confidence
        scorer = ConfidenceScorer()
        confidence_score = scorer.score_response(
            text=response.generated_text,
            domain_relevance=compliance.confidence_score,
        )
        domain_value = compliance.domain.value if compliance.domain else "unknown"
        COMPLIANCE_SCORE.labels(domain_value).observe(confidence_score)
        if compliance.has_warning:
            COMPLIANCE_WARNINGS.labels(domain_value).inc()

        # Inject disclaimer
        injector = DisclaimerInjector()
        answer_with_disclaimer = injector.add_disclaimer(
            text=response.generated_text,
            confidence_score=confidence_score,
            domain=compliance.domain,
        )

        # Build compliance info
        from src.api.schemas import ComplianceInfo

        compliance_info = ComplianceInfo(
            is_valid=compliance.is_valid,
            has_warning=compliance.has_warning,
            confidence_score=confidence_score,
            domain=compliance.domain.value,
            disclaimer=injector.STANDARD_DISCLAIMER,
            issues=compliance.issues,
            warnings=compliance.warnings,
        )

        # Build response
        from src.api.schemas import InferenceMetricsResponse

        metrics_response = None
        if request.include_confidence and response.metrics:
            metrics_response = InferenceMetricsResponse(
                query_tokens=response.metrics.query_tokens,
                generated_tokens=response.metrics.generated_tokens,
                total_tokens=response.metrics.total_tokens,
                inference_time_ms=response.metrics.inference_time_ms,
                tokens_per_second=response.metrics.tokens_per_second,
                memory_used_mb=response.metrics.memory_used_mb,
            )

        return QueryResponse(
            query=request.query,
            answer=answer_with_disclaimer,
            response_text=response.generated_text,
            metrics=metrics_response,
            compliance=compliance_info,
            model_version=inference_engine.model_version,
        )

    except HTTPException:
        raise
    except Exception as e:
        req_id = getattr(http_request.state, "request_id", "")
        logger.error(
            f"Query failed: {e}", extra={"request_id": req_id}, exc_info=True
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Query processing failed: {str(e)}",
        )


@app.post("/api/v1/batch", response_model=BatchQueryResponse)
async def batch_query(
    request: BatchQueryRequest,
    http_request: Request,
    token: Optional[str] = None,
) -> BatchQueryResponse:
    """Process batch of queries.

    Args:
        request: BatchQueryRequest with list of queries
        token: Optional JWT token

    Returns:
        BatchQueryResponse with all results

    Raises:
        HTTPException: If batch size exceeds limit
    """
    if inference_engine is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Model not loaded",
        )

    if len(request.queries) > Config.MAX_BATCH_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Batch size exceeds limit ({Config.MAX_BATCH_SIZE})",
        )

    # Verify authentication
    verify_jwt_token(token)

    results = []
    total_tokens = 0

    for query_req in request.queries:
        # Use existing query endpoint logic
        response_data = await query_legal_faq(query_req, http_request, token)
        results.append(response_data)

        if response_data.metrics:
            total_tokens += response_data.metrics.total_tokens

    return BatchQueryResponse(
        results=results,
        batch_size=len(request.queries),
        total_tokens=total_tokens,
    )


@app.post("/api/v1/feedback", response_model=FeedbackResponse)
async def submit_feedback(
    feedback: FeedbackRequest,
    token: Optional[str] = None,
) -> FeedbackResponse:
    """Submit user feedback on response.

    Args:
        feedback: FeedbackRequest with rating and comments
        token: Optional JWT token

    Returns:
        FeedbackResponse with feedback ID
    """
    # Verify authentication
    verify_jwt_token(token)

    # Log feedback (in production, store in database)
    logger.info(
        f"Feedback received: response_id={feedback.response_id}, "
        f"rating={feedback.rating}, correct={feedback.is_correct}"
    )

    import uuid

    feedback_id = str(uuid.uuid4())

    return FeedbackResponse(
        feedback_id=feedback_id,
        status="received",
    )


@app.get("/api/v1/models")
async def list_models():
    """List available models.

    Returns:
        List of available model information
    """
    if inference_engine is None:
        return {
            "models": [],
            "status": "no model loaded",
        }

    return {
        "models": [
            {
                "version": inference_engine.model_version,
                "name": "Legal FAQ LoRA Adapter",
                "base_model": "meta-llama/Meta-Llama-3.1-8B-Instruct",
                "quantization": "4-bit",
            }
        ],
        "status": "ready",
    }


@app.get("/api/v1/docs")
async def get_docs():
    """API documentation (auto-generated by FastAPI)."""
    return {"message": "See /docs for Swagger UI or /redoc for ReDoc"}


# Error handlers
@app.exception_handler(Exception)
async def general_exception_handler(request, exc):
    """Handle general exceptions."""
    request_id = getattr(request.state, "request_id", "")
    logger.error(
        f"Unhandled exception: {exc}",
        exc_info=True,
        extra={"request_id": request_id},
    )

    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={
            "error": "Internal server error",
            "detail": str(exc),
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.api.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )
