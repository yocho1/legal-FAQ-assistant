#!/usr/bin/env python3
"""
API Schemas - Pydantic models for request/response validation.

Defines all request and response models for the Legal FAQ API.
"""

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    """Legal FAQ query request."""

    query: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Legal question or query",
    )
    context: Optional[str] = Field(
        None,
        max_length=1000,
        description="Optional context or background information",
    )
    temperature: float = Field(
        0.7,
        ge=0.0,
        le=2.0,
        description="Sampling temperature (lower = more deterministic)",
    )
    max_tokens: int = Field(
        512,
        ge=50,
        le=2048,
        description="Maximum response length in tokens",
    )
    include_confidence: bool = Field(
        True,
        description="Include confidence score in response",
    )
    stream: bool = Field(
        False,
        description="Stream response tokens in real-time",
    )

    class Config:
        """Pydantic config."""

        schema_extra = {
            "example": {
                "query": "What constitutes a valid contract?",
                "context": "US Common Law jurisdiction",
                "temperature": 0.7,
                "max_tokens": 512,
            }
        }


class InferenceMetricsResponse(BaseModel):
    """Inference performance metrics."""

    query_tokens: int = Field(..., description="Number of tokens in query")
    generated_tokens: int = Field(..., description="Number of tokens generated")
    total_tokens: int = Field(..., description="Total tokens used")
    inference_time_ms: float = Field(..., description="Inference time in milliseconds")
    tokens_per_second: float = Field(..., description="Generation speed")
    memory_used_mb: float = Field(..., description="GPU memory used in MB")


class ComplianceInfo(BaseModel):
    """Compliance and disclaimer information."""

    is_valid: bool = Field(..., description="Response passes validation")
    has_warning: bool = Field(..., description="Response has warnings")
    confidence_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Confidence score 0.0-1.0",
    )
    domain: str = Field(..., description="Detected legal domain")
    disclaimer: str = Field(..., description="Legal disclaimer text")
    issues: list[str] = Field(default_factory=list, description="Validation issues")
    warnings: list[str] = Field(default_factory=list, description="Warnings")


class QueryResponse(BaseModel):
    """Legal FAQ query response."""

    query: str = Field(..., description="Echo of the user's query")
    answer: str = Field(..., description="Generated response with disclaimer")
    response_text: str = Field(
        ...,
        description="Response text without disclaimer",
    )
    metrics: Optional[InferenceMetricsResponse] = Field(
        None,
        description="Performance metrics",
    )
    compliance: Optional[ComplianceInfo] = Field(
        None,
        description="Compliance validation results",
    )
    model_version: str = Field(..., description="Model version used")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """Pydantic config."""

        schema_extra = {
            "example": {
                "query": "What is a valid contract?",
                "answer": "⚠️ DISCLAIMER: ... A valid contract requires...",
                "response_text": "A valid contract requires offer, acceptance...",
                "compliance": {
                    "is_valid": True,
                    "has_warning": False,
                    "confidence_score": 0.85,
                    "domain": "contract_law",
                    "disclaimer": "⚠️ DISCLAIMER: ...",
                },
                "model_version": "legal-v1.0",
            }
        }


class BatchQueryRequest(BaseModel):
    """Batch query request."""

    queries: list[QueryRequest] = Field(
        ...,
        min_items=1,
        max_items=10,
        description="List of queries (max 10)",
    )


class BatchQueryResponse(BaseModel):
    """Batch query response."""

    results: list[QueryResponse] = Field(..., description="Query results")
    batch_size: int = Field(..., description="Number of queries processed")
    total_tokens: int = Field(..., description="Total tokens used")


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = Field(..., description="Service status (ok, warning, error)")
    model_loaded: bool = Field(..., description="Is model loaded")
    gpu_available: bool = Field(..., description="Is GPU available")
    model_version: str = Field(..., description="Loaded model version")
    uptime_seconds: float = Field(..., description="Service uptime in seconds")


class ErrorResponse(BaseModel):
    """Error response."""

    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(None, description="Error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow)

    class Config:
        """Pydantic config."""

        schema_extra = {
            "example": {
                "error": "Model not loaded",
                "detail": "Call /health to check model status",
            }
        }


class FeedbackRequest(BaseModel):
    """User feedback on response."""

    response_id: str = Field(..., description="ID of the response")
    rating: int = Field(
        ...,
        ge=1,
        le=5,
        description="Rating 1-5 (1=poor, 5=excellent)",
    )
    is_correct: Optional[bool] = Field(
        None,
        description="Is the legal information correct?",
    )
    comments: Optional[str] = Field(
        None,
        max_length=500,
        description="Optional comments",
    )


class FeedbackResponse(BaseModel):
    """Feedback submission response."""

    feedback_id: str = Field(..., description="Feedback ID")
    status: str = Field(..., description="Submission status (received, processed)")
    timestamp: datetime = Field(default_factory=datetime.utcnow)
