# QUICK REFERENCE - TRAINING PIPELINE

## One-Minute Overview

Phase 2 provides **enterprise-grade fine-tuning** for legal domain models using LoRA (70% faster with Unsloth).

```
Legal Q&A Data → Validation → Training → Encrypted Checkpoint → Ready for API
```

---

## Key Files

| File                                 | Purpose                         | LOC  |
| ------------------------------------ | ------------------------------- | ---- |
| `src/training/lora_trainer.py`       | LoRA fine-tuning engine         | 550  |
| `src/training/model_checkpointer.py` | Encrypted checkpoint management | 450  |
| `src/training/train.py`              | CLI launcher                    | 400  |
| `tests/unit/test_training.py`        | 20+ unit tests                  | 450  |
| `docker/Dockerfile.training`         | GPU container                   | 66   |
| `kubernetes/training-job.yml`        | K8s job manifest                | 155  |
| `docs/TRAINING_PIPELINE.md`          | Full guide                      | 400+ |

---

## Quick Commands

### Local Training

```bash
# Basic training
python src/training/train.py --data legal_data.jsonl --output ./checkpoints

# With custom config
python src/training/train.py --config config.json --data legal_data.jsonl

# Resume from checkpoint
python src/training/train.py --command resume --checkpoint legal-v1.0

# List checkpoints
python src/training/train.py --command list

# Export for inference
python src/training/train.py --command export --checkpoint legal-v1.0
```

### Docker Training

```bash
# Build image
docker build -f docker/Dockerfile.training -t legal-faq-training:latest .

# Run training
docker run -v /local/data:/data -e ENCRYPTION_KEY=xxx legal-faq-training:latest \
  python src/training/train.py --data /data/legal_data.jsonl
```

### Kubernetes Training

```bash
# Deploy job
kubectl apply -f kubernetes/training-job.yml

# Monitor
kubectl logs -f -n legal-faq legal-faq-training-job-xxxxx

# Check status
kubectl get jobs -n legal-faq

# Clean up
kubectl delete -f kubernetes/training-job.yml
```

### Testing

```bash
# Run all tests
pytest tests/unit/test_training.py -v

# Run specific test
pytest tests/unit/test_training.py::TestLoRAConfig -v

# With coverage
pytest tests/unit/test_training.py --cov=src.training --cov-report=html
```

---

## Configuration

### Environment Variables

```bash
# Model
MODEL_NAME=meta-llama/Meta-Llama-3.1-8B-Instruct
HUGGING_FACE_TOKEN=hf_xxxxx

# Training
NUM_EPOCHS=3
BATCH_SIZE=8
LEARNING_RATE=0.0001
LORA_RANK=16
LORA_ALPHA=32

# Quantization
USE_4BIT_QUANTIZATION=true
USE_GRADIENT_CHECKPOINTING=true
USE_FLASH_ATTENTION_2=true

# Monitoring
ENABLE_MLFLOW=true
MLFLOW_TRACKING_URI=http://localhost:5000
LOG_LEVEL=INFO

# Security
ENCRYPTION_KEY=your-master-key
```

### JSON Config File

```json
{
  "model_name": "meta-llama/Meta-Llama-3.1-8B-Instruct",
  "lora_rank": 16,
  "lora_alpha": 32,
  "num_train_epochs": 3,
  "per_device_train_batch_size": 8,
  "learning_rate": 0.0001,
  "use_4bit_quantization": true,
  "use_gradient_checkpointing": true,
  "use_mlflow": true
}
```

---

## Python API

### Training

```python
from src.training.lora_trainer import LoRAConfig, LoRATrainer

# Configure
config = LoRAConfig(
    model_name="meta-llama/Meta-Llama-3.1-8B-Instruct",
    lora_rank=16,
    num_train_epochs=3,
    per_device_train_batch_size=8,
    learning_rate=1e-4,
)

# Initialize
trainer = LoRATrainer(config=config, output_dir="./checkpoints")

# Load model
trainer.load_model_and_tokenizer()

# Apply LoRA
trainer.apply_lora()

# Prepare data
train_dataset, eval_dataset = trainer.prepare_data(
    train_data=train_data,
    eval_data=eval_data,
)

# Train
metrics = trainer.train(train_dataset, eval_dataset)
print(f"Loss: {metrics['loss']:.4f}")
```

### Checkpoint Management

```python
from src.training.model_checkpointer import CheckpointManager, CheckpointMetadata
from datetime import datetime

# Manager
manager = CheckpointManager(checkpoint_dir="./checkpoints")

# Save
metadata = CheckpointMetadata(
    timestamp=datetime.utcnow().isoformat(),
    model_name="legal-faq-v1",
    checkpoint_id="legal-v1.0",
    lora_rank=16,
    eval_loss=0.45,
)

path, meta = manager.save_checkpoint(
    model_path="./output",
    checkpoint_name="legal-v1.0",
    metadata=metadata,
    compress=True,
)

# Load
path, meta = manager.load_checkpoint("legal-v1.0", decrypt=True)

# Verify
is_valid = manager.verify_checkpoint("legal-v1.0")

# List
checkpoints = manager.list_checkpoints()
for ckpt in checkpoints:
    print(f"{ckpt['name']}: {ckpt['size_mb']}MB")

# Export for inference
export_path = manager.export_for_inference("legal-v1.0", "./exports")
```

---

## Performance Targets

### Memory Usage

| Configuration  | VRAM | RAM  |
| -------------- | ---- | ---- |
| Full precision | 24GB | 64GB |
| 4-bit          | 8GB  | 16GB |
| 4-bit + LoRA   | 6GB  | 8GB  |

### Speed

| Configuration   | Relative Speed |
| --------------- | -------------- |
| Full precision  | 1.0x           |
| 8-bit           | 1.4x           |
| 4-bit           | 2.5x           |
| 4-bit + Unsloth | 3.5x           |

### Training Time

- Dataset: 100,000 tokens
- GPU: A100 (40GB)
- **Time: ~2 hours**

---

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
# Check data quality first
from src.data_pipeline import DataValidator
validator = DataValidator()
validation = validator.validate_dataset(train_data)

# Adjust learning rate
config.learning_rate = 2e-4

# Reduce weight decay
config.weight_decay = 0.0
```

### GPU Not Detected

```bash
# Check CUDA
python -c "import torch; print(torch.cuda.is_available())"

# Check NVIDIA
nvidia-smi

# Set device explicitly
export CUDA_VISIBLE_DEVICES=0
```

### Import Errors

```bash
# Install dependencies
pip install -r requirements.txt

# Verify installation
python -c "from src.training.lora_trainer import LoRATrainer"
```

---

## Best Practices

1. **Data Quality**: Always validate before training

   ```python
   validation = validator.validate_dataset(data)
   assert validation.is_valid, f"Data issues: {validation.errors}"
   ```

2. **Checkpointing**: Save frequently

   ```python
   # In training loop, checkpoint every 500 steps
   config.save_steps = 500
   ```

3. **Monitoring**: Use MLflow for tracking

   ```bash
   mlflow ui  # Monitor at http://localhost:5000
   ```

4. **Learning Rate**: Start conservative for legal domain

   ```python
   config.learning_rate = 1e-4  # Not 1e-3
   ```

5. **Gradient Clipping**: Prevent explosion

   ```python
   config.max_grad_norm = 0.3
   ```

6. **Warmup**: Stabilize early training
   ```python
   config.warmup_ratio = 0.1
   ```

---

## File Locations

```
legal-FAQ-assistant/
├── src/training/
│   ├── lora_trainer.py       ← Main trainer
│   ├── model_checkpointer.py ← Checkpoint manager
│   └── train.py              ← CLI launcher
├── tests/unit/
│   └── test_training.py      ← Tests
├── docker/
│   └── Dockerfile.training   ← GPU container
├── kubernetes/
│   └── training-job.yml      ← K8s manifest
├── docs/
│   └── TRAINING_PIPELINE.md  ← Full documentation
└── PHASE2_SUMMARY.md         ← This phase summary
```

---

## Resources

- [LoRA Paper](https://arxiv.org/abs/2106.09685)
- [Unsloth Optimization](https://github.com/unslothai/unsloth)
- [Llama 3.1 8B](https://huggingface.co/meta-llama/Meta-Llama-3.1-8B-Instruct)
- [MLflow Documentation](https://mlflow.org/docs/)
- [Kubernetes Training Docs](https://kubernetes.io/docs/)

---

## Support

**Issues?**

1. Check `docs/TRAINING_PIPELINE.md` for detailed guide
2. Review `PHASE2_SUMMARY.md` for architecture
3. Run `pytest tests/unit/test_training.py -v` to verify setup
4. Check logs: `kubectl logs -n legal-faq <pod-name>`

**Next Phase**: See `PHASE3_PREVIEW.md` for Inference API
