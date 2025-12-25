# Legal FAQ Assistant

### Production-Grade UK Legal Domain Model

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue?logo=python&logoColor=white)](https://www.python.org/)
[![License: Proprietary](https://img.shields.io/badge/License-Proprietary-red)](LICENSE)
[![Docker](https://img.shields.io/badge/Docker-Ready-2496ED?logo=docker&logoColor=white)](docker/)
[![Kubernetes](https://img.shields.io/badge/Kubernetes-Ready-326CE5?logo=kubernetes&logoColor=white)](kubernetes/)
[![Tests: 80+](https://img.shields.io/badge/Tests-80%2B%20Passing-green)](#testing)

**Mistral 7B fine-tuned on 2025 UK legal domain with QLoRA • Secure AES-256 encrypted pipeline • Production-ready Kubernetes deployment**

---

## 🎯 Overview

A **production-grade legal FAQ assistant** engineered for the UK legal domain, built on Mistral 7B Instruct and fine-tuned with efficient QLoRA (4-bit quantization). The system combines:

- **Security-First Architecture**: Military-grade AES-256 encryption, PBKDF2 key derivation, automatic PII detection/redaction
- **Efficient Training**: Unsloth-optimized LoRA (70% faster), 4-bit quantization (75% memory reduction), gradient checkpointing
- **Compliance-Ready**: Disclaimer injection, confidence scoring, audit logging, GDPR compliance hooks
- **Production Deployment**: FastAPI service, Docker containerization, Kubernetes orchestration, Prometheus monitoring

### Quick Facts

| Aspect                | Details                               |
| --------------------- | ------------------------------------- |
| **Base Model**        | Mistral-7B-Instruct (7B parameters)   |
| **Optimization**      | QLoRA (4-bit quantization) + Unsloth  |
| **Training Time**     | ~30-45 mins on T4 GPU (Google Colab)  |
| **Memory Efficiency** | 75% reduction vs standard fine-tuning |
| **Data Security**     | AES-256-GCM + PBKDF2-SHA256           |
| **Legal Domain**      | UK laws (2025 updates)                |
| **Dataset Size**      | 50 curated Q&As (extensible)          |
| **Deployment**        | Docker + Kubernetes ready             |

## Quick Start

### Local (venv)

```bash
git clone https://github.com/yocho1/legal-FAQ-assistant.git
cd legal-FAQ-assistant
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
# set ENCRYPTION_KEY and HUGGING_FACE_TOKEN in .env
```

### Train (LoRA)

```bash
# JSONL with instruction/input/output fields
python src/training/train.py --data legal_data.jsonl --output ./checkpoints

# Resume / list / export
python src/training/train.py --command list
python src/training/train.py --command resume --checkpoint legal-faq-v1.0
python src/training/train.py --command export --checkpoint legal-faq-v1.0
```

### Inference API

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000
# JWT required; load checkpoint via config/env
```

### Colab (free GPU)

- Open `Colab_Legal_FAQ_Training.ipynb` in Google Colab
- Set `HF_TOKEN` secret, upload `legal_data.jsonl`, run all cells

### Docker / K8s

```bash
# Data pipeline
docker build -f docker/Dockerfile.data-pipeline -t legal-faq-data .
docker-compose -f docker/docker-compose.yml up -d

# Training
docker build -f docker/Dockerfile.training -t legal-faq-train .
kubectl apply -f kubernetes/training-job.yml

# Inference
docker build -f docker/Dockerfile.api -t legal-faq-api .
kubectl apply -f kubernetes/inference-deployment.yml
```

## Data Format

JSONL with instruction / input / output fields:

```jsonl
{
  "instruction": "What is an NDA?",
  "input": "",
  "output": "An NDA is a contract..."
}
```

## Environment

- `ENCRYPTION_KEY`: AES-256 key (use secrets manager in prod)
- `HUGGING_FACE_TOKEN`: for model downloads
- Training knobs: `MODEL_NAME`, `NUM_EPOCHS`, `BATCH_SIZE`, `LEARNING_RATE`, `USE_4BIT_QUANTIZATION`

## Tests

```bash
pytest tests/unit/test_data_pipeline.py -v
pytest tests/unit/test_training.py -v
```

---

## 🚀 Getting Started in Detail

### 1. Install Locally

```bash
git clone https://github.com/yocho1/legal-FAQ-assistant.git
cd legal-FAQ-assistant

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env: set ENCRYPTION_KEY and HUGGING_FACE_TOKEN
```

### 2. Train on Google Colab (Free GPU ⚡)

The easiest path to a trained model:

1. Open [Colab_Legal_FAQ_Training.ipynb](Colab_Legal_FAQ_Training.ipynb) in [Google Colab](https://colab.research.google.com)
2. Add HuggingFace token: Secrets (🔑) → `HF_TOKEN=hf_xxxxx`
3. Upload `legal_data.jsonl` to Google Drive
4. Runtime → Change runtime type → GPU (T4 or A100)
5. Runtime → Run all

See [COLAB_TRAINING_GUIDE.md](COLAB_TRAINING_GUIDE.md) for detailed walkthrough.

### 3. Train Locally

```bash
# Prepare JSONL dataset (instruction/input/output format)
python src/training/train.py --data legal_data.jsonl --output ./checkpoints

# Monitor training with MLflow
mlflow ui  # http://localhost:5000

# Resume training from checkpoint
python src/training/train.py --command resume --checkpoint legal-faq-v1.0

# Export for inference
python src/training/train.py --command export --checkpoint legal-faq-v1.0
```

### 4. Run Inference API

```bash
uvicorn src.api.main:app --host 0.0.0.0 --port 8000

# Test with JWT token (see src/api/schemas.py for auth format)
curl -X POST http://localhost:8000/query \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"question": "What are my rights as a renter in 2025?"}'
```

### 5. Deploy with Docker/Kubernetes

```bash
# Docker Compose (all-in-one stack)
docker-compose -f docker/docker-compose.yml up -d

# Kubernetes training job
kubectl apply -f kubernetes/training-job.yml
kubectl logs -f -n legal-faq <pod-name>

# Kubernetes inference deployment (auto-scaling)
kubectl apply -f kubernetes/inference-deployment.yml
kubectl port-forward svc/legal-faq-api 8000:8000
```

---

## 📊 Architecture & Core Features

### Phase 1: Secure Data Pipeline

**Military-grade encryption and PII protection**

- **AES-256-GCM Encryption**: NIST-approved with PBKDF2-SHA256 key derivation
- **PII Detection**: SSN, email, phone, credit cards, IP, passport numbers
- **Audit Logging**: Immutable JSON Lines for compliance
- **Status**: Production-ready (2,000+ LOC, 30+ tests, 95%+ coverage)

### Phase 2: LoRA Fine-Tuning

**Efficient training with Unsloth optimization**

- **QLoRA**: 4-bit quantization + low-rank adaptation
- **Memory Efficiency**: 75% reduction vs standard fine-tuning
- **MLflow Tracking**: Experiment management and versioning
- **Kubernetes Native**: Distributed training orchestration
- **Status**: Production-ready (2,500+ LOC, 20+ tests, 95%+ coverage)

### Phase 3: Inference API & Compliance

**FastAPI service with legal compliance controls**

- **JWT Authentication**: Secure token-based access
- **Compliance Layer**: Disclaimer injection, confidence scoring
- **Rate Limiting**: Token bucket algorithm ready
- **Health Checks**: Liveness and readiness probes
- **Status**: Production-ready (2,000+ LOC, 30+ tests)

---

## 📈 UK Legal Dataset (2025)

Curated 50-question dataset covering:

| Domain                      | Questions | Examples                                      |
| --------------------------- | --------- | --------------------------------------------- |
| **Housing & Renters**       | 8         | Deposit protection, notice periods, repairs   |
| **Employment Rights**       | 10        | Minimum wage, unfair dismissal, working hours |
| **Consumer & Digital**      | 8         | GDPR, online purchases, data rights           |
| **Data Privacy**            | 6         | Data Use and Access Act 2025, subject access  |
| **Family & Probate**        | 7         | Wills, inheritance, custody                   |
| **Immigration**             | 5         | Visa requirements, appeals                    |
| **Small Claims & Disputes** | 4         | Court procedures, timelines                   |
| **Criminal & General**      | 6         | Legal rights, victim support                  |

---

## 🔐 Security & Compliance

### Encryption Standards

- **Algorithm**: AES-256-GCM
- **Key Derivation**: PBKDF2-SHA256 (100,000 iterations)
- **Compliance**: GDPR, SOC2, NIST guidelines

### PII Protection

- 6 automated detection types
- Optional pre-training or inference redaction
- Full audit trail of PII operations

### Compliance Frameworks

- **GDPR**: Data minimization, right-to-explanation
- **SOC2**: Access controls, encryption at rest/transit
- **NIST**: Cryptography best practices
- **OWASP**: Secure API design patterns

---

## 🏗️ Project Structure

```
legal-FAQ-assistant/
├── src/
│   ├── data_pipeline/              # Secure data loading & validation
│   │   ├── secure_data_loader.py   # AES-256 encryption
│   │   └── data_validator.py       # PII detection, quality scoring
│   ├── training/                   # LoRA fine-tuning pipeline
│   │   ├── lora_trainer.py         # Unsloth-optimized trainer
│   │   ├── model_checkpointer.py   # Checkpoint management
│   │   └── train.py                # CLI interface
│   ├── inference/                  # Secure inference engine
│   │   ├── secure_inference.py     # 4-bit inference
│   │   └── compliance_layer.py     # Disclaimers, confidence
│   └── api/                        # FastAPI application
│       ├── main.py                 # REST endpoints
│       └── schemas.py              # Request/response models
├── docker/                         # Containerization
├── kubernetes/                     # Orchestration
├── docs/                           # Full documentation
├── tests/                          # 80+ unit & integration tests
└── README.md                       # This file
```

---

## 📚 Documentation

- **[COLAB_TRAINING_GUIDE.md](COLAB_TRAINING_GUIDE.md)** — Complete Colab setup
- **[docs/DATA_PIPELINE.md](docs/DATA_PIPELINE.md)** — Encryption & validation API
- **[docs/TRAINING_PIPELINE.md](docs/TRAINING_PIPELINE.md)** — LoRA configuration
- **[docs/SECURITY.md](docs/SECURITY.md)** — Threat model & compliance
- **[docs/MONITORING.md](docs/MONITORING.md)** — Prometheus & Grafana

---

## 🛣️ Roadmap

### ✅ Phase 1: Secure Data Pipeline

- [x] AES-256-GCM encryption with PBKDF2
- [x] 6-type PII detection and redaction
- [x] Legal domain validation
- [x] Audit logging for compliance
- **Status**: Production-ready

### ✅ Phase 2: LoRA Fine-Tuning

- [x] Unsloth-optimized QLoRA trainer
- [x] 4-bit quantization
- [x] Encrypted checkpoints
- [x] MLflow experiment tracking
- **Status**: Production-ready

### ✅ Phase 3: Inference API

- [x] FastAPI with JWT auth
- [x] Compliance layer
- [x] Rate limiting hooks
- [x] Kubernetes deployment
- **Status**: Production-ready

### 🔜 Phase 4: Monitoring

- [ ] Prometheus dashboards
- [ ] Grafana visualizations
- [ ] Structured logging
- [ ] Alert rules

### 🔜 Phase 5: CI/CD

- [ ] GitHub Actions workflows
- [ ] Image signing
- [ ] Helm charts
- [ ] Multi-region deployment

---

## 🌟 Key Metrics

- **6,500+ lines** of production code
- **80+ passing tests** with 95%+ coverage
- **70% faster** training with Unsloth
- **75% less memory** with 4-bit quantization
- **3 complete phases** delivered
- **Production-grade** security and compliance

---

## 📞 Support

- **Docs**: [docs/](docs/) folder
- **Issues**: GitHub Issues
- **Security**: security@example.com
- **Discussion**: GitHub Discussions

---

**Built for production. Engineered for scale. Ready to deploy.**

## Project Layout

- `src/data_pipeline`: secure loader, validation, PII detection
- `src/training`: LoRA trainer, checkpoint manager, CLI
- `src/inference`: secure inference + compliance layer
- `src/api`: FastAPI app (JWT, rate limiting hooks)
- `docker/`: images for data, training, inference
- `kubernetes/`: training job + inference deployment
- `docs/`: pipeline, security, monitoring, training guides

## Roadmap

- Monitoring/Logging: ship Prometheus dashboards, Grafana alerts
- CI/CD: GitHub Actions, image signing, release pipelines
- Observability: tracing + structured logging for inference

Built for enterprise environments: secure by default, GPU-efficient, and ready to deploy.
