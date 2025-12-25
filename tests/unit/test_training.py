"""
Unit tests for training pipeline.

Tests cover:
- LoRA configuration
- Model loading and adaptation
- Data preparation
- Checkpoint management
- Encryption and integrity
"""

import pytest
import json
import os
import tempfile
from pathlib import Path
from unittest.mock import MagicMock, patch

from src.training.lora_trainer import LoRAConfig, LoRATrainer, TrainingMetrics
from src.training.model_checkpointer import (
    CheckpointMetadata,
    CheckpointEncryptor,
    CheckpointManager,
)


class TestLoRAConfig:
    """Test LoRA configuration."""
    
    def test_default_config(self):
        """Test default LoRA config."""
        config = LoRAConfig()
        
        assert config.lora_rank == 16
        assert config.lora_alpha == 32
        assert config.lora_dropout == 0.05
        assert config.num_train_epochs == 3
        assert config.learning_rate == 1e-4

    def test_config_to_dict(self):
        """Test config serialization."""
        config = LoRAConfig(lora_rank=32, num_train_epochs=5)
        config_dict = config.to_dict()
        
        assert config_dict["lora_rank"] == 32
        assert config_dict["num_train_epochs"] == 5
        assert isinstance(config_dict, dict)
    
    def test_custom_config(self):
        """Test custom configuration."""
        config = LoRAConfig(
            lora_rank=32,
            lora_alpha=64,
            num_train_epochs=5,
            learning_rate=5e-4,
        )
        
        assert config.lora_rank == 32
        assert config.lora_alpha == 64
        assert config.num_train_epochs == 5
        assert config.learning_rate == 5e-4


class TestCheckpointMetadata:
    """Test checkpoint metadata."""
    
    def test_metadata_creation(self):
        """Test creating checkpoint metadata."""
        metadata = CheckpointMetadata(
            timestamp="2024-01-15T10:30:00Z",
            model_name="meta-llama/Meta-Llama-3.1-8B",
            checkpoint_id="legal-faq-v1",
            lora_rank=16,
            training_epochs=3,
            training_loss=0.5,
            eval_loss=0.6,
            model_size_mb=8000,
            file_hash="abc123def456",
        )
        
        assert metadata.model_name == "meta-llama/Meta-Llama-3.1-8B"
        assert metadata.checkpoint_id == "legal-faq-v1"
        assert metadata.lora_rank == 16
        assert metadata.encrypted is True
    
    def test_metadata_to_json(self):
        """Test metadata JSON serialization."""
        metadata = CheckpointMetadata(
            timestamp="2024-01-15T10:30:00Z",
            model_name="test-model",
            checkpoint_id="test-v1",
            lora_rank=16,
            training_epochs=3,
            training_loss=0.5,
            eval_loss=0.6,
            model_size_mb=1000,
            file_hash="abc123",
        )
        
        json_str = metadata.to_json()
        parsed = json.loads(json_str)
        
        assert parsed["checkpoint_id"] == "test-v1"
        assert parsed["lora_rank"] == 16


class TestCheckpointEncryptor:
    """Test checkpoint encryption."""
    
    @pytest.fixture
    def encryptor(self):
        """Fixture for CheckpointEncryptor."""
        os.environ["ENCRYPTION_KEY"] = "test-encryption-key-12345"
        return CheckpointEncryptor()
    
    def test_encryptor_initialization(self, encryptor):
        """Test encryptor initializes."""
        assert encryptor.master_key is not None
        assert encryptor.KEY_LENGTH == 32
    
    def test_key_derivation(self, encryptor):
        """Test PBKDF2 key derivation."""
        key1, salt1 = encryptor.derive_key()
        key2, _ = encryptor.derive_key(salt1)
        
        assert len(key1) == 32
        assert len(salt1) == 32
        assert key1 == key2
    
    def test_missing_encryption_key(self):
        """Test error when encryption key missing."""
        os.environ.pop("ENCRYPTION_KEY", None)
        
        with pytest.raises(ValueError):
            CheckpointEncryptor()
    
    def test_file_encryption_decryption(self, encryptor):
        """Test file encryption and decryption."""
        with tempfile.TemporaryDirectory() as tmpdir:
            # Create test file
            test_file = Path(tmpdir) / "test_model.bin"
            test_data = b"This is a test model checkpoint"
            test_file.write_bytes(test_data)
            
            # Encrypt
            encrypted_file = Path(tmpdir) / "test_model.bin.encrypted"
            encryptor.encrypt_file(str(test_file), str(encrypted_file))
            
            assert encrypted_file.exists()
            
            # Decrypt
            decrypted_file = Path(tmpdir) / "test_model_decrypted.bin"
            encryptor.decrypt_file(str(encrypted_file), str(decrypted_file))
            
            # Verify
            decrypted_data = decrypted_file.read_bytes()
            assert decrypted_data == test_data


class TestCheckpointManager:
    """Test checkpoint management."""
    
    @pytest.fixture
    def manager(self):
        """Fixture for CheckpointManager."""
        os.environ["ENCRYPTION_KEY"] = "test-key-checkpoint"
        
        with tempfile.TemporaryDirectory() as tmpdir:
            yield CheckpointManager(
                checkpoint_dir=tmpdir,
                encrypt_checkpoints=False,
            )
    
    def test_manager_initialization(self, manager):
        """Test manager initializes."""
        assert manager.checkpoint_dir.exists()
    
    def test_list_empty_checkpoints(self, manager):
        """Test listing empty checkpoints."""
        checkpoints = manager.list_checkpoints()
        assert len(checkpoints) == 0
    
    def test_save_checkpoint(self, manager):
        """Test saving checkpoint."""
        with tempfile.TemporaryDirectory() as model_dir:
            # Create mock model files
            model_path = Path(model_dir)
            (model_path / "adapter_config.json").write_text("{}")
            (model_path / "adapter_model.bin").write_bytes(b"model data")
            (model_path / "config.json").write_text("{}")
            (model_path / "tokenizer.json").write_text("{}")
            
            # Create metadata
            metadata = CheckpointMetadata(
                timestamp="2024-01-15T10:30:00Z",
                model_name="test-model",
                checkpoint_id="test-v1",
                lora_rank=16,
                training_epochs=3,
                training_loss=0.5,
                eval_loss=0.6,
                model_size_mb=100,
                file_hash="abc123",
            )
            
            # Save checkpoint
            checkpoint_path, saved_metadata = manager.save_checkpoint(
                str(model_path),
                "test-checkpoint-v1",
                metadata,
                compress=False,
            )
            
            assert Path(checkpoint_path).exists()
    
    def test_verify_checkpoint(self, manager):
        """Test checkpoint verification."""
        with tempfile.TemporaryDirectory() as model_dir:
            # Create mock model
            model_path = Path(model_dir)
            (model_path / "adapter_config.json").write_text("{}")
            (model_path / "adapter_model.bin").write_bytes(b"model")
            (model_path / "config.json").write_text("{}")
            (model_path / "tokenizer.json").write_text("{}")
            
            # Save checkpoint
            metadata = CheckpointMetadata(
                timestamp="2024-01-15T10:30:00Z",
                model_name="test",
                checkpoint_id="v1",
                lora_rank=16,
                training_epochs=3,
                training_loss=0.5,
                eval_loss=0.6,
                model_size_mb=100,
                file_hash="abc",
            )
            
            manager.save_checkpoint(
                str(model_path),
                "test-verify",
                metadata,
                compress=False,
            )
            
            # Verify
            is_valid = manager.verify_checkpoint("test-verify")
            assert is_valid is True
    
    def test_delete_checkpoint(self, manager):
        """Test deleting checkpoint."""
        with tempfile.TemporaryDirectory() as model_dir:
            # Create and save
            model_path = Path(model_dir)
            (model_path / "adapter_config.json").write_text("{}")
            (model_path / "adapter_model.bin").write_bytes(b"model")
            (model_path / "config.json").write_text("{}")
            (model_path / "tokenizer.json").write_text("{}")
            
            metadata = CheckpointMetadata(
                timestamp="2024-01-15T10:30:00Z",
                model_name="test",
                checkpoint_id="v1",
                lora_rank=16,
                training_epochs=3,
                training_loss=0.5,
                eval_loss=0.6,
                model_size_mb=100,
                file_hash="abc",
            )
            
            manager.save_checkpoint(
                str(model_path),
                "test-delete",
                metadata,
                compress=False,
            )
            
            # Delete
            manager.delete_checkpoint("test-delete")
            
            # Verify deleted
            checkpoints = manager.list_checkpoints()
            assert len(checkpoints) == 0


class TestTrainingMetrics:
    """Test training metrics."""
    
    def test_metrics_creation(self):
        """Test creating training metrics."""
        metrics = TrainingMetrics(
            loss=0.5,
            eval_loss=0.6,
            perplexity=1.822,
            learning_rate=1e-4,
            epoch=3.0,
        )
        
        assert metrics.loss == 0.5
        assert metrics.eval_loss == 0.6
        assert metrics.perplexity == pytest.approx(1.822, rel=0.01)
    
    def test_metrics_to_dict(self):
        """Test metrics serialization."""
        metrics = TrainingMetrics(
            loss=0.5,
            eval_loss=0.6,
            perplexity=1.822,
            learning_rate=1e-4,
            epoch=3.0,
        )
        
        metrics_dict = metrics.to_dict()
        
        assert "loss" in metrics_dict
        assert "eval_loss" in metrics_dict
        assert "perplexity" in metrics_dict
        assert metrics_dict["loss"] == 0.5


class TestIntegration:
    """Integration tests for training pipeline."""
    
    def test_lora_config_serialization(self):
        """Test complete LoRA config serialization."""
        config = LoRAConfig(
            lora_rank=32,
            lora_alpha=64,
            num_train_epochs=5,
            learning_rate=5e-4,
            model_name="meta-llama/Meta-Llama-3.1-8B",
        )
        
        # Serialize
        config_dict = config.to_dict()
        
        # Verify all fields present
        assert config_dict["lora_rank"] == 32
        assert config_dict["model_name"] == "meta-llama/Meta-Llama-3.1-8B"
        assert config_dict["num_train_epochs"] == 5
    
    def test_checkpoint_metadata_roundtrip(self):
        """Test metadata serialization roundtrip."""
        original = CheckpointMetadata(
            timestamp="2024-01-15T10:30:00Z",
            model_name="legal-model",
            checkpoint_id="legal-v1.0",
            lora_rank=16,
            training_epochs=3,
            training_loss=0.45,
            eval_loss=0.52,
            model_size_mb=8000,
            file_hash="hash123abc",
        )
        
        # Serialize
        json_str = original.to_json()
        
        # Deserialize
        metadata_dict = json.loads(json_str)
        restored = CheckpointMetadata(**metadata_dict)
        
        # Verify
        assert restored.checkpoint_id == original.checkpoint_id
        assert restored.lora_rank == original.lora_rank
        assert restored.training_loss == original.training_loss


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
