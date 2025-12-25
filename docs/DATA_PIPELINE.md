# LEGAL FAQ ASSISTANT - SECURE DATA PIPELINE MODULE

## Overview

This is the enterprise-grade secure data pipeline for the Legal FAQ Assistant, providing:

- **AES-256-GCM Encryption**: Military-grade encryption at rest for sensitive legal data
- **PII Detection & Redaction**: Automatic detection and removal of personally identifiable information
- **Data Validation**: Legal domain-specific quality checks
- **Audit Logging**: Immutable trails for compliance and forensics
- **Key Management**: Secure key derivation with PBKDF2-SHA256

## Quick Start

### Installation

```bash
# Clone repository
git clone https://github.com/yocho1/legal-FAQ-assistant.git
cd legal-FAQ-assistant

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment template and configure
cp .env.example .env
# Edit .env and set ENCRYPTION_KEY
```

### Basic Usage

```python
from src.data_pipeline import SecureDataLoader, DataValidator

# Initialize secure loader
loader = SecureDataLoader(
    encryption_key="your-master-key",
    enable_audit_logging=True
)

# Load and encrypt data
data = [
    {
        "question": "What is intellectual property?",
        "answer": "IP law protects creations of the mind..."
    }
]

# Save encrypted
loader.save_encrypted_jsonl(data, "legal_data_encrypted.jsonl")

# Load and decrypt
recovered_data = loader.load_encrypted_jsonl("legal_data_encrypted.jsonl")

# Validate dataset
validator = DataValidator()
metrics = validator.get_quality_metrics(recovered_data)
print(f"Quality Score: {metrics.quality_score:.2%}")
```

## Security Architecture

### Encryption Pipeline

```
┌─────────────────────────────────────────────────────────┐
│ Raw Legal Data (Plaintext)                              │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 1. Generate Salt (256-bit, cryptographically random)   │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 2. Derive Key: PBKDF2-SHA256(master_key, salt, 100k)  │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 3. Generate IV (128-bit, cryptographically random)      │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ 4. Encrypt with AES-256-GCM(plaintext, key, iv)        │
└─────────────────────────────────────────────────────────┘
                        ↓
┌─────────────────────────────────────────────────────────┐
│ Output: Salt | IV | Auth Tag | Ciphertext | Metadata    │
│ (All hex-encoded for safe transport/storage)            │
└─────────────────────────────────────────────────────────┘
```

### Key Derivation Security

- **PBKDF2-SHA256** with 100,000 iterations (NIST 2021 recommendation)
- **256-bit salt** prevents rainbow table attacks
- **Master key** sourced from `ENCRYPTION_KEY` environment variable
- **No hardcoded keys** - all secrets from env vars or Vault

### Integrity Verification

- **GCM Authentication Tag**: Detects tampering
- **HMAC-SHA256**: Optional additional integrity check
- **File Hash**: SHA-256 of ciphertext for verification

## Module Components

### `SecureDataLoader`

High-level API for encrypted data operations.

```python
class SecureDataLoader:
    def encrypt_data(text: str, data_version: str) -> (bytes, metadata)
    def decrypt_data(encrypted_package: bytes) -> (str, metadata)
    def save_encrypted_jsonl(data: List[Dict], file_path: str) -> None
    def load_encrypted_jsonl(file_path: str) -> List[Dict]
    def load_from_csv(file_path: str, question_col, answer_col) -> List[Dict]
```

**Features:**

- Transparent encryption/decryption
- Format support: JSONL, CSV, Parquet (with pandas)
- Automatic audit logging
- Metadata preservation

### `DataValidator`

Comprehensive data quality and compliance validation.

```python
class DataValidator:
    def validate_record(record, question_field, answer_field) -> (bool, errors, warnings, pii)
    def validate_dataset(data, ...) -> ValidationResult
    def get_quality_metrics(data, ...) -> DataQualityMetrics
    def redact_dataset(data, ...) -> redacted_data
```

**Features:**

- Field validation (required, length, type checks)
- PII detection (SSN, email, phone, credit card, etc.)
- Duplicate detection
- Legal domain relevance scoring
- Quality metrics calculation

### `PIIDetector`

PII detection using regex patterns and heuristics.

```python
class PIIDetector:
    @staticmethod
    def detect_pii(text: str) -> Dict[PIIType, List[str]]
    @staticmethod
    def redact_pii(text: str, redaction_token: str) -> str
    @staticmethod
    def detect_names(text: str) -> List[str]
```

**Detects:**

- SSN (Social Security Number)
- Credit card numbers
- Email addresses
- Phone numbers
- IP addresses
- Passport/License numbers
- Bank accounts

## Testing

```bash
# Run all tests
pytest tests/ -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html

# Run specific test class
pytest tests/unit/test_data_pipeline.py::TestSecureDataLoader -v

# Run unit tests only
pytest tests/unit/ -v

# Run integration tests
pytest tests/integration/ -v
```

### Test Coverage

- **Encryption/Decryption**: 100+ test cases
- **Key Management**: PBKDF2, salt generation, IV handling
- **PII Detection**: Email, phone, SSN, credit cards, IP addresses
- **Data Validation**: Format, length, duplicates, quality scoring
- **End-to-end**: Full secure pipeline from raw data to encrypted storage

## Docker Deployment

### Build Image

```bash
docker build -f docker/Dockerfile.data-pipeline \
  -t legal-faq-data-pipeline:1.0.0 .
```

### Run Container

```bash
# Set environment variables
export ENCRYPTION_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")

# Run with docker-compose (includes Redis, PostgreSQL, Prometheus)
docker-compose -f docker/docker-compose.yml up -d

# Run single container
docker run -e ENCRYPTION_KEY="$ENCRYPTION_KEY" \
  -v /path/to/data:/data \
  legal-faq-data-pipeline:1.0.0
```

### Security Features

- Non-root user (`legaldatapipe`)
- Read-only filesystem (where applicable)
- Dropped Linux capabilities
- Health checks enabled
- Network isolation via bridge network

## Configuration

### Environment Variables

```bash
# Required
ENCRYPTION_KEY=your-secure-32-byte-master-key-here

# Optional
ENABLE_PII_REDACTION=true
ENABLE_AUDIT_LOGGING=true
AUDIT_LOG_PATH=/var/log/legal-faq/audit.log
LOG_LEVEL=INFO
```

### Audit Logging

All encryption/decryption operations logged to JSON Lines format:

```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "action": "encrypt_data",
  "status": "success",
  "details": {
    "data_size": 1024,
    "encrypted_size": 2048,
    "file_hash": "abc123def456...",
    "algorithm": "AES-256-GCM"
  }
}
```

## Compliance

### Standards Compliance

- **NIST Guidelines**: PBKDF2-SHA256, 100k iterations
- **OWASP**: Defense in depth, input validation
- **GDPR**: Right to explanation, data minimization
- **SOC2**: Audit trails, access controls, encryption

### Legal Domain Features

- Automatic legal keyword validation
- Domain-specific quality scoring
- Legal disclaimer injection ready
- Client-side PII redaction option

## Performance

### Benchmarks

| Operation                       | Time   | Notes                |
| ------------------------------- | ------ | -------------------- |
| Encrypt 1MB text                | ~50ms  | AES-256-GCM          |
| Decrypt 1MB text                | ~45ms  | With integrity check |
| Key derivation                  | ~200ms | PBKDF2-SHA256 (100k) |
| PII detection (1KB)             | ~5ms   | Regex-based          |
| Dataset validation (1k records) | ~2s    | Quality scoring      |

### Optimization Tips

- Use streaming for large files
- Batch encrypt/decrypt operations
- Cache derived keys when using same salt
- Use multiprocessing for dataset operations

## Advanced Usage

### Custom Key Management

```python
from src.data_pipeline import EncryptionKeyManager

# Use custom key manager
key_manager = EncryptionKeyManager(master_key="your-custom-key")
key, salt = key_manager.derive_key()
iv = key_manager.generate_iv()
```

### Dataset Redaction

```python
validator = DataValidator(enable_pii_redaction=True)

# Redact PII before training
redacted_data = validator.redact_dataset(
    data,
    redaction_token="[LEGAL_ENTITY]"
)

# Save redacted version
loader.save_encrypted_jsonl(redacted_data, "redacted.jsonl")
```

### Quality Metrics

```python
metrics = validator.get_quality_metrics(data)

print(f"Total records: {metrics.total_records}")
print(f"Duplicates: {metrics.duplicate_records}")
print(f"With PII: {metrics.records_with_pii}")
print(f"Avg question length: {metrics.average_question_length:.0f}")
print(f"Unique questions: {metrics.unique_questions}")
print(f"Quality score: {metrics.quality_score:.1%}")
```

## Troubleshooting

### "ENCRYPTION_KEY environment variable not set"

```bash
# Generate secure key
export ENCRYPTION_KEY=$(python -c "import secrets; print(secrets.token_urlsafe(32))")

# Verify it's set
echo $ENCRYPTION_KEY
```

### "Decryption failed (integrity check failed)"

Indicates data tampering or corruption:

- Check file not corrupted
- Verify correct ENCRYPTION_KEY is used
- Ensure file wasn't partially overwritten

### "PII detected: [PIIType.EMAIL]"

Data contains PII that should be redacted:

```python
# Option 1: Redact before encryption
redacted = validator.redact_dataset(data)

# Option 2: Redact during loading
data_with_pii = loader.load_encrypted_jsonl("data.jsonl")
redacted = validator.redact_dataset(data_with_pii)
```

## API Reference

See [SECURITY.md](docs/SECURITY.md) for detailed threat model and security analysis.
See [API.md](docs/API.md) for complete API documentation.

## Contributing

Contributions welcome! Please:

1. Follow PEP8 + type hints
2. Add tests for new features
3. Update docstrings
4. Run `black`, `mypy`, `pytest`

## License

Proprietary - Legal AI Security Team

## Support

- **Issues**: GitHub Issues
- **Security**: security@example.com (responsible disclosure)
- **Docs**: https://docs.example.com/legal-faq
