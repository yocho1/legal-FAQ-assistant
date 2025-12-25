# PHASE 3 PREVIEW - INFERENCE API & COMPLIANCE

**Status**: Coming Next  
**Estimated Scope**: 1,500+ LOC, 5 new files  
**Timeline**: Following Phase 2 completion

## Overview

Phase 3 builds the production-ready inference API layer on top of the fine-tuned models from Phase 2. This includes:

1. **Secure Inference Engine** - FastAPI server with JWT authentication
2. **Compliance Layer** - Disclaimer injection, confidence scoring, citation tracking
3. **Integration Tests** - End-to-end testing of inference pipeline
4. **API Documentation** - OpenAPI/Swagger specifications
5. **Docker & Kubernetes** - Inference service deployment

## Architecture

```
User/Client
    ↓
[Load Balancer]
    ↓
[API Gateway - FastAPI]
    ├─ Authentication (JWT)
    ├─ Rate Limiting
    ├─ Request Validation
    └─ Logging
    ↓
[Query Processor]
    ├─ Tokenize input
    ├─ Format as prompt
    └─ Call model
    ↓
[LoRA Model (Inference)]
    ├─ Llama 3.1 8B (quantized)
    ├─ LoRA adapters loaded
    └─ Fast inference (4-bit)
    ↓
[Response Generator]
    ├─ Decode tokens
    ├─ Post-process text
    └─ Extract metadata
    ↓
[Compliance Layer]
    ├─ Calculate confidence
    ├─ Inject disclaimer
    ├─ Add citations
    └─ Validate response
    ↓
[Response Formatter]
    ├─ JSON serialization
    ├─ Metadata inclusion
    └─ Audit logging
    ↓
Client Response (with compliance metadata)
```

## Key Components

### 1. src/inference/secure_inference.py (600+ LOC)

**Purpose**: Load fine-tuned models and execute inference

**Classes:**

- `InferenceConfig`: Configuration for inference settings

  - Model path and checkpoint name
  - Quantization settings
  - Max sequence length and tokens
  - Temperature and top-p sampling
  - Device and precision settings

- `LoRAInference`: Lightweight inference engine

  - Load model from checkpoint
  - Prepare prompts (Q&A format)
  - Generate responses with sampling
  - Stream token generation (optional)
  - Performance metrics tracking

- `ResponseMetadata`: Structured response information
  - Generated tokens and IDs
  - Confidence score
  - Inference time
  - Model version
  - Encoding/decoding details

**Methods:**

- `load_model()`: Load LoRA adapter from encrypted checkpoint
- `prepare_prompt()`: Format user query as instruction
- `generate()`: Run inference with sampling parameters
- `stream_generate()`: Stream tokens in real-time
- `get_metrics()`: Extract inference performance

**Features:**

- 4-bit inference for speed and memory
- Streaming response support
- Batch inference capability
- Performance monitoring
- Graceful degradation on GPU OOM
- Token counting and limiting

**Example:**

```python
from src.inference.secure_inference import LoRAInference, InferenceConfig

config = InferenceConfig(
    checkpoint_path="./checkpoints/legal-v1.0",
    max_new_tokens=512,
    temperature=0.7,
    top_p=0.95,
)

inference = LoRAInference(config)
inference.load_model()

response = inference.generate(
    query="What are the requirements for a valid contract?"
)

print(response.generated_text)
print(f"Confidence: {response.metadata.confidence_score}")
print(f"Time: {response.metadata.inference_time_ms}ms")
```

---

### 2. src/inference/compliance_layer.py (350+ LOC)

**Purpose**: Add legal compliance metadata to responses

**Classes:**

- `ComplianceConfig`: Compliance settings

  - Disclaimer text (customizable)
  - Confidence threshold for warnings
  - Citation requirements
  - Jurisdiction information
  - Escalation rules

- `ComplianceValidator`: Validate response quality

  - Check length boundaries
  - Detect legal terminology accuracy
  - Identify uncertain assertions
  - Flag citations needed
  - Validate legal domain coverage

- `DisclaimerInjector`: Add legal disclaimers

  - Standard "not legal advice" disclaimer
  - Jurisdiction-specific disclaimers
  - Confidence-based disclaimers
  - Context-aware message injection
  - Multi-language support

- `CitationTracker`: Track and validate sources

  - Link to legal sources
  - Track precedent references
  - Validate source authenticity
  - Generate bibliographies
  - Create audit trail

- `ConfidenceScorer`: Score response reliability
  - Linguistic confidence metrics
  - Domain expertise scoring
  - Assertion certainty estimation
  - Training data relevance scoring
  - Output confidence interval

**Methods:**

- `validate_response()`: Check compliance requirements
- `score_confidence()`: Calculate response reliability (0.0-1.0)
- `add_disclaimer()`: Inject appropriate warnings
- `track_citations()`: Link sources
- `generate_audit_trail()`: Create compliance log

**Example:**

```python
from src.inference.compliance_layer import ComplianceValidator, DisclaimerInjector

response_text = "A valid contract requires offer, acceptance, and consideration."
response_tokens = 50

# Validate compliance
validator = ComplianceValidator()
validation = validator.validate_response(
    text=response_text,
    domain="contract_law",
)

# Add disclaimer
injector = DisclaimerInjector()
compliant_response = injector.add_disclaimer(
    text=response_text,
    confidence_score=0.85,
    jurisdiction="US",
)

# Output:
# "This is not legal advice. [DISCLAIMER MESSAGE]
#  A valid contract requires offer, acceptance, and consideration."
```

---

### 3. src/api/routers.py (400+ LOC)

**Purpose**: FastAPI route handlers for inference API

**Routes:**

- `POST /api/v1/query` - Ask legal question

  - Request: Query text, optional context
  - Response: Answer with metadata
  - Auth: JWT required
  - Rate limit: 100 req/min per user

- `GET /api/v1/models` - List available models

  - Response: Available checkpoints and metadata
  - No auth required (public endpoint)

- `GET /api/v1/health` - Health check

  - Response: Model status, GPU status
  - No auth required

- `POST /api/v1/batch` - Batch query processing

  - Request: Array of queries
  - Response: Array of answers
  - Auth: JWT required
  - Max batch size: 10

- `GET /api/v1/metrics` - Inference metrics

  - Response: Latency, throughput, accuracy
  - Auth: JWT required (admin only)

- `POST /api/v1/feedback` - User feedback on response
  - Request: Query ID, rating, comments
  - Response: Acknowledgment
  - Auth: JWT required

**Features:**

- Request validation with Pydantic models
- Response compression (gzip)
- CORS configuration for web clients
- Request/response logging
- Error handling and status codes
- OpenAPI/Swagger documentation

**Example:**

```python
from fastapi import FastAPI, Depends, HTTPException
from src.api.schemas import QueryRequest, QueryResponse

app = FastAPI(title="Legal FAQ API", version="1.0.0")

@app.post("/api/v1/query", response_model=QueryResponse)
async def query_legal_faq(
    request: QueryRequest,
    user_id: str = Depends(verify_jwt_token),
):
    """
    Query the legal FAQ assistant.

    Returns answer with confidence score and disclaimers.
    """
    # Inference and compliance logic
    pass
```

---

### 4. tests/integration/test_inference.py (350+ LOC)

**Purpose**: End-to-end inference testing

**Test Suites:**

- `TestInferenceBasics` (5 tests)

  - Load model
  - Generate response
  - Check output format
  - Validate metadata
  - Handle edge cases

- `TestCompliance` (5 tests)

  - Disclaimer injection
  - Confidence scoring
  - Citation tracking
  - Response validation
  - Domain checking

- `TestAPIEndpoints` (8 tests)

  - Health check
  - Query endpoint
  - Batch endpoint
  - Model list endpoint
  - Error handling
  - Authentication
  - Rate limiting
  - Response format

- `TestPerformance` (4 tests)

  - Latency benchmarks
  - Throughput testing
  - Memory usage
  - GPU efficiency

- `TestSecurity` (4 tests)
  - JWT validation
  - SQL injection prevention
  - Rate limit enforcement
  - Audit logging
  - CORS headers

**Total:** 25+ integration tests

---

### 5. docker/Dockerfile.api (50+ lines)

**Purpose**: Production inference API container

**Features:**

- Base: `python:3.11-slim`
- FastAPI with Uvicorn
- Model loading on startup
- Health checks
- Non-root user
- Security hardening
- Graceful shutdown
- Resource limits

**Environment:**

```dockerfile
FROM python:3.11-slim

# Install dependencies
RUN pip install fastapi uvicorn transformers peft

# Copy code
COPY src/ /app/src/
COPY requirements.txt /app/

# Non-root user
RUN useradd -m -u 1000 api_user
USER api_user

# Health check
HEALTHCHECK --interval=30s CMD python -c "..."

ENTRYPOINT ["python", "-m", "uvicorn", "src.api.main:app"]
```

**Build & Run:**

```bash
docker build -f docker/Dockerfile.api -t legal-faq-api:latest .
docker run -p 8000:8000 -e MODEL_PATH=./checkpoints/legal-v1.0 legal-faq-api:latest
```

---

### 6. kubernetes/inference-deployment.yml (200+ lines)

**Purpose**: Kubernetes Deployment for inference service

**Components:**

1. **Deployment**: legal-faq-api

   - Replicas: 3 (auto-scaling 1-10)
   - Image: legal-faq-api:latest
   - Container port: 8000

2. **Service**: legal-faq-api-service

   - Type: LoadBalancer
   - Port: 80 → 8000

3. **Horizontal Pod Autoscaler**

   - CPU target: 70%
   - Min replicas: 1
   - Max replicas: 10
   - Scale-up: < 30 seconds

4. **ConfigMap**: api-config

   - MODEL_PATH
   - LOG_LEVEL
   - MAX_BATCH_SIZE
   - JWT_EXPIRY

5. **Secret**: api-secrets

   - JWT_SECRET
   - ENCRYPTION_KEY
   - DB_PASSWORD

6. **Ingress**: api-ingress
   - Host: api.legal-faq.example.com
   - TLS certificate
   - Rate limiting

**Deployment:**

```bash
kubectl apply -f kubernetes/inference-deployment.yml
```

---

## API Specifications

### Request Schema

```python
class QueryRequest(BaseModel):
    """Legal FAQ query request."""

    query: str  # The legal question
    context: Optional[str] = None  # Optional context
    temperature: float = 0.7  # 0.0-1.0, lower = more deterministic
    max_tokens: int = 512  # Max response length
    include_confidence: bool = True  # Include confidence score
    user_id: Optional[str] = None  # For audit logging

    class Config:
        schema_extra = {
            "example": {
                "query": "What constitutes a valid contract?",
                "context": "US Common Law",
                "temperature": 0.7,
            }
        }
```

### Response Schema

```python
class QueryResponse(BaseModel):
    """Legal FAQ query response."""

    query: str  # Echo of user query
    answer: str  # Generated response
    metadata: ResponseMetadata
    compliance: ComplianceMetadata

    class ResponseMetadata(BaseModel):
        confidence_score: float  # 0.0-1.0
        inference_time_ms: int
        tokens_used: int
        model_version: str

    class ComplianceMetadata(BaseModel):
        disclaimer: str  # Legal disclaimer
        has_warning: bool
        citations: List[Citation]
        domain_confidence: float  # Legal domain relevance
```

---

## Performance Goals

| Metric          | Target                  |
| --------------- | ----------------------- |
| Latency (p50)   | < 500ms                 |
| Latency (p99)   | < 2s                    |
| Throughput      | 100 queries/min per pod |
| Memory per pod  | < 16GB                  |
| GPU utilization | 60-80%                  |
| Cost per query  | < $0.01                 |

---

## Security Features

1. **Authentication**

   - JWT with RS256 signing
   - Token expiry: 1 hour
   - Refresh token mechanism

2. **Authorization**

   - Role-based access control (RBAC)
   - User quotas and rate limiting
   - API key management

3. **Data Protection**

   - HTTPS/TLS 1.3
   - Request/response encryption
   - CORS whitelist
   - CSRF protection

4. **Audit & Compliance**
   - Query logging (encrypted)
   - User action audit trail
   - Compliance report generation
   - GDPR request handling

---

## Testing Strategy

| Test Type         | Count   | Coverage            |
| ----------------- | ------- | ------------------- |
| Unit tests        | 15+     | Core functions      |
| Integration tests | 25+     | API endpoints       |
| Performance tests | 5+      | Load testing        |
| Security tests    | 5+      | Auth, rate limiting |
| **Total**         | **50+** | **95%+**            |

---

## Documentation

### Phase 3 Docs

1. **API_DOCUMENTATION.md** - OpenAPI/Swagger specs
2. **COMPLIANCE_GUIDE.md** - Disclaimer and citation handling
3. **DEPLOYMENT_INFERENCE.md** - Production deployment
4. **TROUBLESHOOTING_INFERENCE.md** - Common issues

---

## Deliverables Checklist

- [ ] `src/inference/secure_inference.py` - 600+ LOC
- [ ] `src/inference/compliance_layer.py` - 350+ LOC
- [ ] `src/api/routers.py` - 400+ LOC
- [ ] `src/api/schemas.py` - 200+ LOC (request/response models)
- [ ] `src/api/main.py` - 150+ LOC (FastAPI app setup)
- [ ] `tests/integration/test_inference.py` - 350+ LOC, 25+ tests
- [ ] `docker/Dockerfile.api` - Production-grade
- [ ] `kubernetes/inference-deployment.yml` - Auto-scaling
- [ ] `docs/API_DOCUMENTATION.md` - Comprehensive API guide
- [ ] `docs/COMPLIANCE_GUIDE.md` - Disclaimer handling

**Total for Phase 3:** 2,500+ LOC, 25+ integration tests, comprehensive documentation

---

## Next Phase (Phase 4)

After inference API is complete, Phase 4 will add:

- **Monitoring & Logging**: Prometheus metrics, ELK stack integration
- **Analytics**: Query analytics, performance dashboards
- **Feedback Loop**: User ratings, model improvement signals
- **Advanced Features**: Context retention, multi-turn conversations

---

## How Phase 3 Builds on Phase 2

**Phase 2 Outputs** → **Phase 3 Inputs**

1. Fine-tuned LoRA adapters (encrypted checkpoints)
   → Loaded by InferenceConfig and LoRAInference

2. Training metrics and model metadata
   → Used for confidence scoring in ComplianceLayer

3. Data validation pipeline
   → Reused for input validation in API

4. Audit logging infrastructure
   → Extended for inference audit trails

5. Docker & Kubernetes patterns
   → Applied to inference service deployment

---

**Status**: Ready to implement Phase 3 after Phase 2 verification  
**Estimated Duration**: 2-3 days for full Phase 3 development and testing  
**Priority**: High - Inference API enables user-facing features
