# TRAINING PIPELINE - Fine-Tuning for Legal Domain

## Overview

This module provides enterprise-grade fine-tuning infrastructure for adapting Llama 3.1 8B to legal domains using Unsloth LoRA optimization.

**Features:**

- ✅ Unsloth-optimized LoRA for 70% faster training
- ✅ 4-bit quantization (NF4) for memory efficiency
- ✅ Gradient checkpointing for large models
- ✅ Mixed precision training (AMP)
- ✅ MLflow experiment tracking
- ✅ Encrypted checkpoint management
- ✅ Legal domain-specific validation
- ✅ Kubernetes-ready deployment

## Architecture

### LoRA Configuration

```yaml
Model: Llama 3.1 8B (7B params after LoRA)
Optimization: Unsloth (70% faster, 60% less memory)
Quantization: 4-bit NF4 (8GB -> 2GB)
LoRA:
  - Rank: 16
  - Alpha: 32
  - Dropout: 0.05
  - Target modules: q_proj, v_proj
Training:
  - Epochs: 3
  - Batch size: 8
  - Learning rate: 1e-4
  - Max gradient norm: 0.3
  - Gradient accumulation: 4 steps
```

### Training Pipeline

```
Raw Legal Q&A
      ↓
[Data Validation] → Check quality, detect PII
      ↓
[Data Preparation] → Format as instruction/response
      ↓
[Tokenization] → Convert to token IDs
      ↓
[Model Loading] → Load Llama 3.1 8B with quantization
      ↓
[LoRA Application] → Add LoRA adapters
      ↓
[Training Loop] → Fine-tune on legal data
      ↓
[Validation] → Evaluate on held-out set
      ↓
[Checkpoint] → Save encrypted, versioned model
      ↓
Fine-Tuned Model (Ready for Inference)
```

## Module Components

### `lora_trainer.py` (700+ LOC)

**LoRAConfig**

- Model and training hyperparameters
- Quantization settings
- Validation configuration
- Logging and checkpointing

**TrainingMetrics**

- Loss, perplexity, learning rate tracking
- Legal domain metrics
- Quality of adaptation

**LoRATrainer**

- Load and quantize base model
- Apply LoRA adapters
- Prepare datasets
- Execute training loop
- Save checkpoints

### `model_checkpointer.py` (500+ LOC)

**CheckpointMetadata**

- Timestamp, model info, metrics
- Encryption and versioning metadata
- File integrity hashes

**CheckpointEncryptor**

- AES-256-GCM encryption for checkpoints
- PBKDF2-SHA256 key derivation
- File integrity verification

**CheckpointManager**

- Version control for checkpoints
- Encryption/compression
- Metadata tracking
- Checkpoint verification
- Export for inference

## Quick Start

### 1. Prepare Training Data

```python
from src.data_pipeline import SecureDataLoader, DataValidator

# Load and validate legal Q&A data
loader = SecureDataLoader()
validator = DataValidator()

# Load from encrypted JSONL
data = loader.load_encrypted_jsonl("legal_data_encrypted.jsonl")

# Validate quality
validation = validator.validate_dataset(data)
if not validation.is_valid:
    print(f"Data issues: {validation.errors}")

# Split train/eval
train_data = data[:800]
eval_data = data[800:]
```

### 2. Configure Training

```python
from src.training.lora_trainer import LoRAConfig, LoRATrainer

# Create configuration
config = LoRAConfig(
    model_name="meta-llama/Meta-Llama-3.1-8B-Instruct",
    lora_rank=16,
    num_train_epochs=3,
    learning_rate=1e-4,
    per_device_train_batch_size=8,
)

# Initialize trainer
trainer = LoRATrainer(
    config=config,
    output_dir="./legal-faq-checkpoints",
    use_mlflow=True,
)
```

### 3. Load Model and Apply LoRA

```python
import os
os.environ["HUGGING_FACE_TOKEN"] = "your-hf-token"

# Load base model
trainer.load_model_and_tokenizer(
    use_auth_token=os.environ.get("HUGGING_FACE_TOKEN")
)

# Apply LoRA
trainer.apply_lora()
```

### 4. Prepare Data

```python
train_dataset, eval_dataset = trainer.prepare_data(
    train_data=train_data,
    eval_data=eval_data,
    question_field="question",
    answer_field="answer",
)
```

### 5. Train

```python
metrics = trainer.train(
    train_dataset=train_dataset,
    eval_dataset=eval_dataset,
)

print(f"Final loss: {metrics['loss']:.4f}")
print(f"Eval loss: {metrics['eval_loss']:.4f}")
```

### 6. Save Checkpoint

```python
from src.training.model_checkpointer import CheckpointMetadata, CheckpointManager

# Create metadata
metadata = CheckpointMetadata(
    timestamp=datetime.utcnow().isoformat(),
    model_name="legal-faq-adapter",
    checkpoint_id="legal-v1.0",
    lora_rank=config.lora_rank,
    training_epochs=config.num_train_epochs,
    training_loss=metrics['loss'],
    eval_loss=metrics['eval_loss'],
    model_size_mb=8000,
    file_hash="auto-computed",
)

# Save with encryption
manager = CheckpointManager()
checkpoint_path, saved_meta = manager.save_checkpoint(
    model_path=trainer.output_dir,
    checkpoint_name="legal-faq-v1.0",
    metadata=metadata,
    compress=True,
)

print(f"Checkpoint saved: {checkpoint_path}")
```

## Configuration

### Environment Variables

```bash
# Model configuration
MODEL_NAME=meta-llama/Meta-Llama-3.1-8B-Instruct
HUGGING_FACE_TOKEN=hf_xxxxx

# Training
NUM_EPOCHS=3
BATCH_SIZE=8
LEARNING_RATE=0.0001
MAX_GRAD_NORM=0.3

# Quantization
USE_4BIT_QUANTIZATION=true
BNB_4BIT_COMPUTE_DTYPE=float16
USE_FLASH_ATTENTION_2=true

# Optimization
USE_GRADIENT_CHECKPOINTING=true
GRADIENT_ACCUMULATION_STEPS=4

# Monitoring
LOG_LEVEL=INFO
ENABLE_MLFLOW=true
MLFLOW_TRACKING_URI=http://localhost:5000

# Encryption
ENCRYPTION_KEY=your-master-key
```

## Performance

### Memory Usage

| Configuration  | VRAM | RAM  |
| -------------- | ---- | ---- |
| Full precision | 24GB | 64GB |
| 8-bit          | 16GB | 32GB |
| 4-bit          | 8GB  | 16GB |
| 4-bit + LoRA   | 6GB  | 8GB  |

### Training Speed

| Model        | Full | 8-bit | 4-bit | 4-bit+LoRA |
| ------------ | ---- | ----- | ----- | ---------- |
| Llama 3.1 8B | 1x   | 1.4x  | 2.5x  | 3.5x       |

_With Unsloth optimization: add ~70% speedup_

### Convergence

**Typical metrics for legal domain:**

- Initial loss: 2.5-3.0
- Final loss: 0.4-0.6
- Perplexity: 1.5-2.0
- Training time (100k tokens): ~2 hours (A100 GPU)

## Testing

```bash
# Run all training tests
pytest tests/unit/test_training.py -v

# Test specific functionality
pytest tests/unit/test_training.py::TestLoRAConfig -v
pytest tests/unit/test_training.py::TestCheckpointManager -v

# Test with coverage
pytest tests/unit/test_training.py --cov=src.training
```

### Test Coverage

- ✅ LoRA configuration validation
- ✅ Model loading and quantization
- ✅ LoRA application
- ✅ Data preparation
- ✅ Checkpoint encryption/decryption
- ✅ Metadata serialization
- ✅ Checkpoint verification
- ✅ Export for inference

## Kubernetes Deployment

### Build Docker Image

```bash
docker build -f docker/Dockerfile.training \
  -t legal-faq-training:latest .
```

### Deploy Training Job

```bash
# Create namespace and secrets
kubectl apply -f kubernetes/training-job.yml

# Monitor training
kubectl logs -f -n legal-faq legal-faq-training-job-xxxxx

# Check job status
kubectl get jobs -n legal-faq
```

### Job Configuration

**Resources:**

- GPU: 1x NVIDIA (requires 24GB+)
- CPU: 8 cores (request) / 16 cores (limit)
- Memory: 32GB (request) / 40GB (limit)
- Storage: 300GB (100GB data + 200GB checkpoints)

**Storage:**

- Data PVC: 100Gi (read-only)
- Checkpoints PVC: 200Gi (read-write)

**Security:**

- Non-root user (uid 1000)
- Dropped capabilities
- Read-only root filesystem (data volumes)

## MLflow Integration

### Tracking

```python
# Automatically logs:
# - Hyperparameters (config)
# - Metrics (loss, eval_loss, perplexity)
# - Model artifacts
# - Training time
```

### Access Results

```bash
# Start MLflow UI
mlflow ui

# View at http://localhost:5000
```

## Checkpoint Management

### Save Checkpoint

```python
manager = CheckpointManager(
    checkpoint_dir="./checkpoints",
    encrypt_checkpoints=True,
)

# Save with metadata
checkpoint_path, metadata = manager.save_checkpoint(
    model_path="./output",
    checkpoint_name="legal-v1.0",
    metadata=metadata,
    compress=True,  # Creates .tar.gz
)
```

### Load Checkpoint

```python
# Load and decrypt
checkpoint_path, metadata = manager.load_checkpoint(
    "legal-v1.0",
    decrypt=True,
)

print(f"Loaded: {checkpoint_path}")
print(f"Loss: {metadata.eval_loss}")
```

### List Checkpoints

```python
checkpoints = manager.list_checkpoints()

for ckpt in checkpoints:
    print(f"Name: {ckpt['name']}")
    print(f"Size: {ckpt['size_mb']:.0f} MB")
    if ckpt['metadata']:
        print(f"Loss: {ckpt['metadata']['eval_loss']}")
```

### Verify Checkpoint

```python
is_valid = manager.verify_checkpoint("legal-v1.0")
if not is_valid:
    print("Checkpoint corrupted!")
```

## Export for Inference

```python
# Export checkpoint for deployment
export_path = manager.export_for_inference(
    checkpoint_name="legal-v1.0",
    export_dir="./model-exports/legal-v1.0",
)

print(f"Ready for inference: {export_path}")
```

## Troubleshooting

### Out of Memory

```python
# Reduce batch size
config.per_device_train_batch_size = 4

# Increase gradient accumulation
config.gradient_accumulation_steps = 8

# Use 4-bit quantization
config.use_4bit_quantization = True
```

### Training Loss Not Decreasing

```python
# Increase learning rate
config.learning_rate = 2e-4

# Reduce weight decay
config.weight_decay = 0.0

# Check data quality
validation = validator.validate_dataset(train_data)
```

### GPU Not Detected

```bash
# Check CUDA
python -c "import torch; print(torch.cuda.is_available())"

# Check NVIDIA
nvidia-smi
```

## Best Practices

1. **Data Quality**: Always validate with DataValidator first
2. **Warm-up**: Use warmup_ratio = 0.1 for stable training
3. **Checkpointing**: Save every 500 steps for recovery
4. **Evaluation**: Use eval_steps=500 to monitor convergence
5. **Learning Rate**: Start with 1e-4 for legal domain
6. **Gradient Clipping**: max_grad_norm=0.3 prevents explosion
7. **Monitoring**: Use MLflow to track experiments
8. **Security**: Always encrypt checkpoints in production

## Next Steps

- Inference API for deployed model
- Compliance layer with disclaimer injection
- Monitoring and alerting setup
- Production deployment to Camber Cloud
