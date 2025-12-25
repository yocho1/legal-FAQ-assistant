#!/usr/bin/env python3
"""
Training Launcher - Orchestrates fine-tuning pipeline end-to-end.

Provides CLI interface for:
- Loading encrypted training data
- Configuring LoRA parameters
- Running training jobs
- Managing checkpoints
- Monitoring metrics

Usage:
    python src/training/train.py --config config.yaml --output ./checkpoints
    python src/training/train.py --resume ./checkpoints/legal-v1.0
"""

import argparse
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Optional

import torch
from dotenv import load_dotenv

from src.data_pipeline import DataValidator, SecureDataLoader
from src.training.lora_trainer import LoRAConfig, LoRATrainer
from src.training.model_checkpointer import (
    CheckpointManager,
    CheckpointMetadata,
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def load_configuration(config_path: Optional[str] = None) -> LoRAConfig:
    """Load training configuration from file or environment."""
    if config_path and Path(config_path).exists():
        logger.info(f"Loading config from {config_path}")
        with open(config_path) as f:
            config_dict = json.load(f)
        return LoRAConfig(**config_dict)

    # Load from environment variables
    logger.info("Loading config from environment variables")
    return LoRAConfig(
        model_name=os.getenv("MODEL_NAME", "meta-llama/Meta-Llama-3.1-8B-Instruct"),
        lora_rank=int(os.getenv("LORA_RANK", "16")),
        lora_alpha=int(os.getenv("LORA_ALPHA", "32")),
        lora_dropout=float(os.getenv("LORA_DROPOUT", "0.05")),
        num_train_epochs=int(os.getenv("NUM_EPOCHS", "3")),
        per_device_train_batch_size=int(os.getenv("BATCH_SIZE", "8")),
        learning_rate=float(os.getenv("LEARNING_RATE", "0.0001")),
        max_grad_norm=float(os.getenv("MAX_GRAD_NORM", "0.3")),
        warmup_ratio=float(os.getenv("WARMUP_RATIO", "0.1")),
        weight_decay=float(os.getenv("WEIGHT_DECAY", "0.01")),
        gradient_accumulation_steps=int(
            os.getenv("GRADIENT_ACCUMULATION_STEPS", "4")
        ),
        use_4bit_quantization=os.getenv("USE_4BIT_QUANTIZATION", "true").lower()
        == "true",
        use_gradient_checkpointing=os.getenv("USE_GRADIENT_CHECKPOINTING", "true").lower()
        == "true",
        use_flash_attention_2=os.getenv("USE_FLASH_ATTENTION_2", "true").lower()
        == "true",
        use_mlflow=os.getenv("ENABLE_MLFLOW", "true").lower() == "true",
        mlflow_exp_name=os.getenv("MLFLOW_EXP_NAME", "legal-faq-training"),
    )


def load_training_data(
    data_path: str,
    encrypted: bool = True,
    encryption_key: Optional[str] = None,
) -> tuple[list[dict], list[dict]]:
    """Load and split training/eval data."""
    logger.info(f"Loading training data from {data_path}")

    loader = SecureDataLoader()

    # Load data
    if encrypted:
        if not encryption_key:
            encryption_key = os.getenv("ENCRYPTION_KEY")
        data = loader.load_encrypted_jsonl(data_path, encryption_key)
    else:
        data = loader.load_from_csv(data_path) or []

    logger.info(f"Loaded {len(data)} samples")

    # Validate data quality
    validator = DataValidator()
    validation_result = validator.validate_dataset(data)

    if not validation_result.is_valid:
        logger.warning(
            f"Data validation issues: {validation_result.errors}"
        )

    metrics = validation_result.data_quality_metrics
    logger.info(
        f"Data quality: Coverage={metrics.completeness:.1%}, "
        f"Legal terms={metrics.legal_term_coverage:.1%}"
    )

    # Split data
    split_idx = int(0.8 * len(data))
    train_data = data[:split_idx]
    eval_data = data[split_idx:]

    logger.info(f"Train: {len(train_data)}, Eval: {len(eval_data)}")

    return train_data, eval_data


def run_training(
    config: LoRAConfig,
    train_data: list[dict],
    eval_data: list[dict],
    output_dir: str = "./legal-faq-checkpoints",
    checkpoint_name: Optional[str] = None,
) -> tuple[str, dict]:
    """Execute training pipeline."""
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    logger.info("Initializing LoRA Trainer")
    trainer = LoRATrainer(config=config, output_dir=str(output_path))

    logger.info("Loading model and tokenizer")
    trainer.load_model_and_tokenizer(
        use_auth_token=os.getenv("HUGGING_FACE_TOKEN")
    )

    logger.info("Applying LoRA adapters")
    trainer.apply_lora()

    logger.info("Preparing datasets")
    train_dataset, eval_dataset = trainer.prepare_data(
        train_data=train_data,
        eval_data=eval_data,
        question_field="question",
        answer_field="answer",
    )

    logger.info("Starting training")
    metrics = trainer.train(
        train_dataset=train_dataset,
        eval_dataset=eval_dataset,
    )

    logger.info(f"Training completed")
    logger.info(f"  Loss: {metrics.get('loss', 'N/A'):.4f}")
    logger.info(f"  Eval Loss: {metrics.get('eval_loss', 'N/A'):.4f}")

    # Save checkpoint
    manager = CheckpointManager(
        checkpoint_dir=str(output_path),
        encrypt_checkpoints=True,
    )

    if not checkpoint_name:
        checkpoint_name = f"legal-faq-{datetime.utcnow().strftime('%Y%m%d-%H%M%S')}"

    logger.info(f"Saving checkpoint: {checkpoint_name}")

    metadata = CheckpointMetadata(
        timestamp=datetime.utcnow().isoformat(),
        model_name=config.model_name,
        checkpoint_id=checkpoint_name,
        lora_rank=config.lora_rank,
        training_epochs=config.num_train_epochs,
        training_loss=metrics.get("loss", 0.0),
        eval_loss=metrics.get("eval_loss", 0.0),
        model_size_mb=8000,  # Llama 3.1 8B
        file_hash="auto-computed",
    )

    checkpoint_path, _ = manager.save_checkpoint(
        model_path=str(output_path),
        checkpoint_name=checkpoint_name,
        metadata=metadata,
        compress=True,
    )

    logger.info(f"Checkpoint saved: {checkpoint_path}")

    return checkpoint_path, metrics


def resume_training(
    checkpoint_path: str,
    train_data: list[dict],
    eval_data: list[dict],
    config: LoRAConfig,
    output_dir: str = "./legal-faq-checkpoints",
) -> tuple[str, dict]:
    """Resume training from checkpoint."""
    logger.info(f"Resuming from checkpoint: {checkpoint_path}")

    manager = CheckpointManager(checkpoint_dir=output_dir)

    # Load checkpoint
    loaded_path, metadata = manager.load_checkpoint(checkpoint_path, decrypt=True)
    logger.info(f"Checkpoint loaded: {loaded_path}")

    # Continue training
    metrics = run_training(
        config=config,
        train_data=train_data,
        eval_data=eval_data,
        output_dir=output_dir,
        checkpoint_name=f"{checkpoint_path}-resumed",
    )

    return metrics[0], metrics[1]


def export_checkpoint(
    checkpoint_path: str,
    output_dir: str = "./model-exports",
    checkpoint_name: str = "legal-faq",
) -> str:
    """Export checkpoint for inference."""
    logger.info(f"Exporting checkpoint: {checkpoint_path}")

    manager = CheckpointManager()

    # Load and decrypt checkpoint
    loaded_path, _ = manager.load_checkpoint(checkpoint_path, decrypt=True)

    # Export for inference
    export_path = manager.export_for_inference(
        checkpoint_name=checkpoint_path,
        export_dir=f"{output_dir}/{checkpoint_name}",
    )

    logger.info(f"Checkpoint exported: {export_path}")
    return export_path


def list_checkpoints(checkpoint_dir: str = "./legal-faq-checkpoints"):
    """List all available checkpoints."""
    manager = CheckpointManager(checkpoint_dir=checkpoint_dir)

    checkpoints = manager.list_checkpoints()

    if not checkpoints:
        logger.info("No checkpoints found")
        return

    logger.info(f"Available checkpoints ({len(checkpoints)}):")
    for ckpt in checkpoints:
        metadata_str = ""
        if ckpt.get("metadata"):
            meta = ckpt["metadata"]
            metadata_str = (
                f" [Loss: {meta.get('eval_loss', 'N/A'):.4f}, "
                f"Size: {ckpt.get('size_mb', 0):.0f}MB]"
            )

        logger.info(f"  - {ckpt['name']}{metadata_str}")


def main():
    """Main CLI entrypoint."""
    parser = argparse.ArgumentParser(
        description="Train legal FAQ assistant with LoRA"
    )

    parser.add_argument(
        "--command",
        choices=["train", "resume", "export", "list"],
        default="train",
        help="Command to execute",
    )

    parser.add_argument(
        "--config",
        type=str,
        help="Path to training config JSON",
    )

    parser.add_argument(
        "--data",
        type=str,
        required=False,
        help="Path to training data (encrypted JSONL or CSV)",
    )

    parser.add_argument(
        "--output",
        type=str,
        default="./legal-faq-checkpoints",
        help="Output directory for checkpoints",
    )

    parser.add_argument(
        "--checkpoint",
        type=str,
        help="Checkpoint name (for resume/export)",
    )

    parser.add_argument(
        "--encryption-key",
        type=str,
        help="Encryption key for data (default: env var ENCRYPTION_KEY)",
    )

    parser.add_argument(
        "--unencrypted",
        action="store_true",
        help="Data is unencrypted",
    )

    parser.add_argument(
        "--no-mlflow",
        action="store_true",
        help="Disable MLflow tracking",
    )

    parser.add_argument(
        "--gpu",
        type=int,
        default=0,
        help="GPU device ID",
    )

    args = parser.parse_args()

    # Load environment
    load_dotenv()

    # Set GPU
    os.environ["CUDA_VISIBLE_DEVICES"] = str(args.gpu)

    # Verify GPU
    if not torch.cuda.is_available():
        logger.warning("CUDA not available, training will be slow")

    # Load configuration
    config = load_configuration(args.config)

    if args.no_mlflow:
        config.use_mlflow = False

    try:
        if args.command == "train":
            if not args.data:
                raise ValueError("--data required for training")

            train_data, eval_data = load_training_data(
                data_path=args.data,
                encrypted=not args.unencrypted,
                encryption_key=args.encryption_key,
            )

            checkpoint_path, metrics = run_training(
                config=config,
                train_data=train_data,
                eval_data=eval_data,
                output_dir=args.output,
            )

            logger.info("Training completed successfully")

        elif args.command == "resume":
            if not args.checkpoint:
                raise ValueError("--checkpoint required for resume")
            if not args.data:
                raise ValueError("--data required for resume")

            train_data, eval_data = load_training_data(
                data_path=args.data,
                encrypted=not args.unencrypted,
                encryption_key=args.encryption_key,
            )

            checkpoint_path, metrics = resume_training(
                checkpoint_path=args.checkpoint,
                train_data=train_data,
                eval_data=eval_data,
                config=config,
                output_dir=args.output,
            )

            logger.info("Training resumed and completed")

        elif args.command == "export":
            if not args.checkpoint:
                raise ValueError("--checkpoint required for export")

            export_path = export_checkpoint(
                checkpoint_path=args.checkpoint,
                output_dir=args.output,
            )

            logger.info(f"Export successful: {export_path}")

        elif args.command == "list":
            list_checkpoints(checkpoint_dir=args.output)

    except Exception as e:
        logger.error(f"Training failed: {e}", exc_info=True)
        return 1

    return 0


if __name__ == "__main__":
    exit(main())
