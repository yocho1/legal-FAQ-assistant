# Security Architecture & Threat Model

## Overview

This document outlines the security design of the Legal FAQ Assistant, including threat model analysis, security controls, and compliance framework.

## Threat Model

### Assets

1. **Training Data**: Sensitive legal documents and Q&A pairs
2. **Fine-tuned Model**: Proprietary legal domain model
3. **User Queries**: Potentially sensitive legal questions
4. **Model Responses**: Legal advice (compliance-critical)
5. **Audit Logs**: Compliance records

### Threat Actors

1. **External Attackers**: Unauthorized access to data/model
2. **Insider Threats**: Malicious employees or compromised credentials
3. **Competitors**: Model/data theft
4. **Regulators**: Compliance violations

### Attack Vectors

| Threat                           | Likelihood | Impact   | Mitigation                        |
| -------------------------------- | ---------- | -------- | --------------------------------- |
| Data breach (encryption failure) | Low        | Critical | AES-256-GCM with key rotation     |
| Model extraction attacks         | Medium     | High     | Model watermarking, rate limiting |
| PII leakage in training          | Medium     | Critical | PII detection & redaction         |
| Unauthorized API access          | Low        | High     | JWT + rate limiting               |
| Model poisoning                  | Low        | Critical | Data validation, audit logging    |
| Audit log tampering              | Low        | Critical | Immutable append-only logs        |

## Security Controls

### 1. Data Encryption

#### AES-256-GCM

- **Algorithm**: AES with Galois/Counter Mode (GCM)
- **Key Size**: 256 bits (military-grade)
- **Authentication Tag**: 128 bits (GCM provides authentication)
- **Nonce/IV**: 128 bits (randomly generated for each encryption)

**Design:**

```
Plaintext → [PBKDF2 Derivation] → AES-256-GCM(key, IV) → Ciphertext
                ↓
            (Master Key + Salt)
            (100k iterations)
```

#### Key Derivation

- **KDF**: PBKDF2-SHA256
- **Iterations**: 100,000 (NIST 2021 recommendation)
- **Salt**: 256-bit random salt (per encryption)
- **Output**: 256-bit key for AES

**Benefits:**

- Resistant to brute force attacks
- Different salt prevents rainbow tables
- NIST-approved algorithm

### 2. PII Detection & Redaction

#### Detectable PII Types

```python
PIIType = {
    "SSN": r"\b(?!000|666|9\d{2})\d{3}[-]?(?!00)\d{2}[-]?(?!0000)\d{4}\b",
    "CREDIT_CARD": "Visa/MC/AMEX patterns",
    "EMAIL": r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",
    "PHONE": "US phone patterns",
    "PASSPORT": r"\b[A-Z]{1,2}[0-9]{6,9}\b",
    "IP_ADDRESS": "IPv4 patterns",
}
```

#### Redaction Strategy

Before Model Training:

1. Scan all Q&A pairs for PII
2. Flag records with PII (audit trail)
3. Option 1: Redact with `[REDACTED]` token
4. Option 2: Exclude record entirely
5. Maintain mapping for data recovery if needed

### 3. Authentication & Authorization

#### API Authentication

```
Client Request
    ↓
[JWT Token Check]
    ↓
├─→ Valid signature? ✓
├─→ Not expired? ✓
├─→ User role in allowed list? ✓
    ↓
[Rate Limit Check]
    ↓
├─→ Requests/hour < limit? ✓
    ↓
[Route Handler]
```

#### JWT Claims

```json
{
  "sub": "user-id-123",
  "role": "legal_advisor",
  "org": "acme-corp",
  "exp": 1704067200,
  "iat": 1704063600,
  "scopes": ["read:faq", "write:feedback"]
}
```

#### RBAC Roles

```yaml
admin:
  - read:audit_logs
  - write:policies
  - manage:users

legal_advisor:
  - read:faq
  - write:feedback
  - read:own_responses

user:
  - read:faq_public
  - write:questions
```

### 4. Audit Logging

#### What's Logged

```json
{
  "timestamp": "2024-01-15T10:30:45.123Z",
  "request_id": "550e8400-e29b-41d4-a716-446655440000",
  "action": "query_faq",
  "actor": "user-123",
  "resource": "faq-id-456",
  "status": "success|failure",
  "details": {
    "query": "[redacted for PII]",
    "confidence_score": 0.92,
    "latency_ms": 245
  }
}
```

#### Audit Trail Security

- **Immutable**: Append-only PostgreSQL table
- **Signed**: HMAC-SHA256 signature chain (entry n signs entry n+1)
- **Retention**: 7 years minimum (legal requirement)
- **Encryption**: TLS in transit, at-rest encrypted

### 5. Secure Key Management

#### Master Key Storage

**Production (Camber Cloud):**

```
HashiCorp Vault
    ├─ Secret Engine: Key/Value v2
    ├─ Path: secret/legal-faq/encryption
    ├─ Rotate: Quarterly
    └─ Access: RBAC, audit logged
```

**Development:**

```
.env file (LOCAL ONLY)
    ├─ Never commit to Git
    ├─ Use .env.example template
    └─ Rotate before production
```

**Rotation Strategy:**

```
1. Generate new master key
2. Re-encrypt all data with new key (background job)
3. Keep old key in Vault for 30 days (recovery)
4. Retire old key after 30 days
5. Audit trail: all key usage logged
```

### 6. Network Security

#### TLS/SSL

- **Minimum Version**: TLS 1.3
- **Ciphers**: AEAD only (ChaCha20-Poly1305, AES-GCM)
- **HSTS**: Enable with 1-year max-age
- **Certificate**: Let's Encrypt (auto-rotate)

#### VPC Isolation (Camber Cloud)

```
┌─────────────────────────────────────┐
│ Private VPC (legal-faq)             │
├─────────────────────────────────────┤
│ ┌────────────────────────────────┐  │
│ │ Private Subnets               │  │
│ │ ├─ Data Pipeline (10.0.1.0/24)│  │
│ │ ├─ API Service (10.0.2.0/24)  │  │
│ │ └─ Database (10.0.3.0/24)     │  │
│ └────────────────────────────────┘  │
│           ↑                          │
│ ┌─────────┴──────────────────────┐  │
│ │ NAT Gateway (egress only)      │  │
│ └────────────────────────────────┘  │
└─────────────────────────────────────┘
        ↓
   ┌────────────────┐
   │ Internet (ALB) │
   └────────────────┘
```

#### Network Policies

```yaml
Ingress:
  - Port 443 (TLS) from: Load Balancer
  - Port 5432 (PostgreSQL) from: Application pods
  - Port 6379 (Redis) from: Application pods

Egress:
  - Port 443 (TLS) to: Internet (HF Hub, AWS, etc.)
  - Port 53 (DNS) to: DNS servers
  - All internal IPs
```

### 7. Container Security

#### Non-Root User

```dockerfile
RUN groupadd -r legaldatapipe && useradd -r -g legaldatapipe legaldatapipe
USER legaldatapipe
```

#### Capability Dropping

```dockerfile
RUN setcap -r /usr/bin/python3
# Or in K8s securityContext
securityContext:
  capabilities:
    drop:
      - ALL
    add:
      - NET_BIND_SERVICE
```

#### Image Scanning

```bash
# Trivy vulnerability scan
trivy image legal-faq-data-pipeline:1.0.0

# Syft SBOM generation
syft legal-faq-data-pipeline:1.0.0 -o json > sbom.json
```

## Compliance Framework

### Standards & Regulations

| Standard      | Coverage                                      | Status            |
| ------------- | --------------------------------------------- | ----------------- |
| **NIST**      | Cryptography, key management                  | ✅ Compliant      |
| **OWASP**     | Top 10 vulnerabilities, secure coding         | ✅ Compliant      |
| **GDPR**      | Data minimization, right to explanation       | ✅ Compliant      |
| **SOC2**      | Access controls, audit trails                 | ✅ Compliant      |
| **HIPAA**     | (N/A - not healthcare, but practices aligned) | ✅ Best practices |
| **ISO 27001** | Information security management               | 🔄 In progress    |

### GDPR Compliance

1. **Right to Explanation**

   - Confidence scores for every response
   - Citation of sources in responses
   - Explanation of decision logic

2. **Data Minimization**

   - PII redaction before training
   - Query redaction in logs
   - Minimal data retention (30 days default)

3. **Consent & Processing**

   - Explicit user consent for Q&A
   - Processing agreement with users
   - Audit trail of all processing

4. **Data Subject Rights**
   - Right to access own data (API endpoint)
   - Right to deletion (GDPR delete job)
   - Right to portability

### SOC2 Controls

**CC (Common Criteria)**

- CC6.1: Logical access control
- CC7.2: System monitoring & alerting
- CC6.2: Encryption standards

**AT (Availability & Processing Integrity)**

- AT7.1: Data encryption
- AT7.2: Backup procedures
- AT7.3: Disaster recovery testing

## Security Incident Response

### Incident Classification

| Severity | Impact                             | Response Time |
| -------- | ---------------------------------- | ------------- |
| **P1**   | Data breach, model extraction      | 1 hour        |
| **P2**   | Authentication bypass, PII leak    | 4 hours       |
| **P3**   | Configuration error, warning signs | 24 hours      |
| **P4**   | Monitoring gaps, security updates  | 5 days        |

### Response Playbook

```
1. DETECT & ALERT
   └─ Automated alerts from Prometheus
   └─ Manual investigation of anomalies

2. CONTAIN
   └─ Kill compromised processes
   └─ Isolate affected systems
   └─ Preserve forensic evidence

3. ERADICATE
   └─ Identify root cause
   └─ Patch vulnerability
   └─ Rotate credentials

4. RECOVER
   └─ Restore from backups (encrypted)
   └─ Verify integrity
   └─ Resume operations

5. COMMUNICATE
   └─ Notify affected users
   └─ File regulatory reports
   └─ Update incident log
```

## Security Testing

### Continuous Security

```bash
# Static Analysis
bandit -r src/                           # Python security
semgrep --config=p/security-audit src/

# Dependency Scanning
pip-audit --requirement requirements.txt
safety check

# Container Scanning
trivy image legal-faq-data-pipeline:latest

# SAST/DAST
./scripts/run_security_tests.sh
```

### Penetration Testing

- **Quarterly**: External penetration test
- **Semi-annual**: Red team exercise
- **Post-incident**: Ad-hoc security audit

## Security Updates

### Vulnerability Management

1. **Monitoring**

   - GitHub dependabot alerts
   - PyPI security advisories
   - CVE databases (NVD)

2. **Assessment**

   - CVSS score evaluation
   - Business impact analysis
   - Exploit availability check

3. **Patching**
   - High: 48-hour emergency patch
   - Medium: Next release cycle (2 weeks)
   - Low: Next major release

## Responsible Disclosure

**Report security vulnerabilities to**: security@example.com

**PGP Key**: [GPG Key ID]

**Response SLA**: 48 hours

See [SECURITY_POLICY.md](SECURITY_POLICY.md) for full details.

---

**Last Updated**: January 15, 2024
**Next Review**: April 15, 2024
