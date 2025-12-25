git clone https://github.com/yocho1/legal-FAQ-assistant.git
docker-compose -f docker/docker-compose.yml logs -f
docker-compose -f docker/docker-compose.yml down

# Legal FAQ Assistant

Production-grade legal FAQ assistant: secure data pipeline, LoRA fine-tuning, and inference API with compliance controls. Built to ship on Kubernetes and scale.

**Current Status**: Phase 1 ✅ | Phase 2 ✅ | Phase 3 ✅ | Ready for production

## Highlights

- Security-first: AES-256-GCM, PBKDF2, PII detection/redaction, audit logging
- Fine-tuning: Unsloth-optimized LoRA, 4-bit quantization, gradient checkpointing, MLflow tracking
- Inference: FastAPI service with JWT auth, compliance layer (disclaimers, confidence flags), rate limiting hooks
- Deployment: Docker images for data, training, inference; Kubernetes manifests for jobs and deployments
- Monitoring-ready: Prometheus scrape targets + placeholders for dashboards/alerts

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
