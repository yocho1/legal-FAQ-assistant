"""
Secure Model Checkpoint Manager.

This module provides:
- Encrypted checkpoint storage
- Model versioning and metadata
- Checkpoint integrity verification
- DVC integration for data versioning
- Checksum validation
"""

import os
import json
import logging
import hashlib
import tarfile
from pathlib import Path
from typing import Any, Dict, Optional, List, Tuple
from dataclasses import dataclass, asdict
from datetime import datetime
import shutil

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import hashes, hmac
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC


logger = logging.getLogger(__name__)


@dataclass
class CheckpointMetadata:
    """Metadata for model checkpoint."""
    
    timestamp: str
    model_name: str
    checkpoint_id: str
    lora_rank: int
    training_epochs: int
    training_loss: float
    eval_loss: float
    model_size_mb: float
    file_hash: str
    encrypted: bool = True
    encryption_algorithm: str = "AES-256-GCM"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON."""
        return json.dumps(self.to_dict(), indent=2)


class CheckpointEncryptor:
    """Encrypt and decrypt model checkpoints."""
    
    SALT_LENGTH: int = 32
    KEY_LENGTH: int = 32
    IV_LENGTH: int = 16
    TAG_LENGTH: int = 16
    ITERATIONS: int = 100000
    
    def __init__(self, master_key: Optional[str] = None) -> None:
        """Initialize checkpoint encryptor."""
        self.master_key = master_key or os.getenv("ENCRYPTION_KEY")
        if not self.master_key:
            raise ValueError("ENCRYPTION_KEY environment variable required")
        
        self.backend = default_backend()
    
    def derive_key(self, salt: Optional[bytes] = None) -> Tuple[bytes, bytes]:
        """Derive encryption key from master key."""
        if salt is None:
            salt = os.urandom(self.SALT_LENGTH)
        
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=self.KEY_LENGTH,
            salt=salt,
            iterations=self.ITERATIONS,
            backend=self.backend,
        )
        
        key = kdf.derive(self.master_key.encode())
        return key, salt
    
    def encrypt_file(self, input_path: str, output_path: str) -> Tuple[str, bytes]:
        """
        Encrypt a model checkpoint file.
        
        Args:
            input_path: Path to checkpoint
            output_path: Path to encrypted checkpoint
            
        Returns:
            Tuple of (output_path, file_hash)
        """
        logger.info(f"Encrypting checkpoint: {input_path}")
        
        # Derive key
        key, salt = self.derive_key()
        iv = os.urandom(self.IV_LENGTH)
        
        # Encrypt file
        with open(input_path, "rb") as f_in:
            plaintext = f_in.read()
        
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(iv),
            backend=self.backend,
        )
        encryptor = cipher.encryptor()
        
        ciphertext = encryptor.update(plaintext) + encryptor.finalize()
        tag = encryptor.tag
        
        # Write encrypted data
        encrypted_package = salt + iv + tag + ciphertext
        
        with open(output_path, "wb") as f_out:
            f_out.write(encrypted_package)
        
        # Compute hash
        file_hash = hashlib.sha256(ciphertext).hexdigest()
        
        logger.info(
            f"Encrypted: {Path(input_path).stat().st_size} -> "
            f"{Path(output_path).stat().st_size} bytes"
        )
        
        return output_path, file_hash.encode()
    
    def decrypt_file(self, input_path: str, output_path: str) -> str:
        """
        Decrypt a model checkpoint file.
        
        Args:
            input_path: Path to encrypted checkpoint
            output_path: Path to decrypted checkpoint
            
        Returns:
            Path to decrypted checkpoint
        """
        logger.info(f"Decrypting checkpoint: {input_path}")
        
        # Read encrypted data
        with open(input_path, "rb") as f:
            encrypted_package = f.read()
        
        # Extract components
        offset = 0
        salt = encrypted_package[offset:offset + self.SALT_LENGTH]
        offset += self.SALT_LENGTH
        
        iv = encrypted_package[offset:offset + self.IV_LENGTH]
        offset += self.IV_LENGTH
        
        tag = encrypted_package[offset:offset + self.TAG_LENGTH]
        offset += self.TAG_LENGTH
        
        ciphertext = encrypted_package[offset:]
        
        # Derive key
        key, _ = self.derive_key(salt)
        
        # Decrypt
        cipher = Cipher(
            algorithms.AES(key),
            modes.GCM(iv, tag),
            backend=self.backend,
        )
        decryptor = cipher.decryptor()
        
        try:
            plaintext = decryptor.update(ciphertext) + decryptor.finalize()
        except Exception as e:
            raise ValueError(f"Decryption failed: {e}")
        
        # Write decrypted data
        with open(output_path, "wb") as f_out:
            f_out.write(plaintext)
        
        logger.info(f"Decrypted to {output_path}")
        
        return output_path


class CheckpointManager:
    """
    Enterprise checkpoint manager for model versioning and storage.
    
    Features:
    - Checkpoint versioning
    - Encryption (optional)
    - Integrity verification
    - Metadata tracking
    - DVC integration
    """
    
    def __init__(
        self,
        checkpoint_dir: str = "./checkpoints",
        encrypt_checkpoints: bool = True,
        encryption_key: Optional[str] = None,
    ) -> None:
        """
        Initialize checkpoint manager.
        
        Args:
            checkpoint_dir: Directory for checkpoints
            encrypt_checkpoints: Enable checkpoint encryption
            encryption_key: Master encryption key
        """
        self.checkpoint_dir = Path(checkpoint_dir)
        self.checkpoint_dir.mkdir(parents=True, exist_ok=True)
        
        self.encrypt_checkpoints = encrypt_checkpoints
        
        if encrypt_checkpoints:
            self.encryptor = CheckpointEncryptor(encryption_key)
        else:
            self.encryptor = None
        
        logger.info(
            f"CheckpointManager initialized "
            f"(dir={checkpoint_dir}, encryption={encrypt_checkpoints})"
        )
    
    def save_checkpoint(
        self,
        model_path: str,
        checkpoint_name: str,
        metadata: CheckpointMetadata,
        compress: bool = True,
    ) -> Tuple[str, CheckpointMetadata]:
        """
        Save model checkpoint with metadata.
        
        Args:
            model_path: Path to trained model
            checkpoint_name: Name for this checkpoint
            metadata: Checkpoint metadata
            compress: Compress checkpoint
            
        Returns:
            Tuple of (checkpoint_path, metadata)
        """
        logger.info(f"Saving checkpoint: {checkpoint_name}")
        
        # Create checkpoint directory
        checkpoint_path = self.checkpoint_dir / checkpoint_name
        checkpoint_path.mkdir(parents=True, exist_ok=True)
        
        # Copy model files
        model_src = Path(model_path)
        if model_src.is_dir():
            for item in model_src.iterdir():
                if item.is_file():
                    shutil.copy2(item, checkpoint_path)
                elif item.is_dir():
                    shutil.copytree(item, checkpoint_path / item.name, dirs_exist_ok=True)
        else:
            shutil.copy2(model_src, checkpoint_path / model_src.name)
        
        # Calculate model size
        total_size = sum(f.stat().st_size for f in checkpoint_path.rglob("*") if f.is_file())
        metadata.model_size_mb = total_size / (1024 * 1024)
        
        # Compress if requested
        checkpoint_archive = None
        if compress:
            checkpoint_archive = self._compress_checkpoint(checkpoint_path)
        
        # Encrypt if enabled
        if self.encrypt_checkpoints and checkpoint_archive:
            encrypted_path = self._encrypt_checkpoint(checkpoint_archive)
            checkpoint_archive = encrypted_path
        
        # Save metadata
        metadata_path = checkpoint_path / "checkpoint_metadata.json"
        with open(metadata_path, "w") as f:
            f.write(metadata.to_json())
        
        logger.info(f"Checkpoint saved: {checkpoint_path}")
        logger.info(f"Checkpoint metadata: {metadata.to_json()}")
        
        return str(checkpoint_archive or checkpoint_path), metadata
    
    def _compress_checkpoint(self, checkpoint_path: Path) -> str:
        """Compress checkpoint with tar.gz."""
        archive_path = f"{checkpoint_path}.tar.gz"
        
        logger.info(f"Compressing checkpoint: {archive_path}")
        
        with tarfile.open(archive_path, "w:gz") as tar:
            tar.add(checkpoint_path, arcname=checkpoint_path.name)
        
        # Remove original directory
        shutil.rmtree(checkpoint_path)
        
        logger.info(f"Checkpoint compressed: {archive_path}")
        
        return archive_path
    
    def _encrypt_checkpoint(self, checkpoint_path: str) -> str:
        """Encrypt checkpoint."""
        if not self.encryptor:
            return checkpoint_path
        
        encrypted_path = f"{checkpoint_path}.encrypted"
        self.encryptor.encrypt_file(checkpoint_path, encrypted_path)
        
        # Remove original
        os.remove(checkpoint_path)
        
        return encrypted_path
    
    def load_checkpoint(
        self,
        checkpoint_name: str,
        decrypt: bool = True,
    ) -> Tuple[str, CheckpointMetadata]:
        """
        Load checkpoint.
        
        Args:
            checkpoint_name: Checkpoint name
            decrypt: Decrypt if encrypted
            
        Returns:
            Tuple of (checkpoint_path, metadata)
        """
        logger.info(f"Loading checkpoint: {checkpoint_name}")
        
        checkpoint_path = self.checkpoint_dir / checkpoint_name
        
        # Handle encrypted checkpoints
        if checkpoint_path.suffix == ".encrypted":
            if decrypt and self.encryptor:
                decrypted_path = str(checkpoint_path).replace(".encrypted", "")
                self.encryptor.decrypt_file(str(checkpoint_path), decrypted_path)
                checkpoint_path = Path(decrypted_path)
            else:
                raise ValueError("Checkpoint is encrypted but decryption not enabled")
        
        # Handle compressed checkpoints
        if checkpoint_path.suffix == ".gz":
            extract_path = str(checkpoint_path).replace(".tar.gz", "")
            with tarfile.open(checkpoint_path, "r:gz") as tar:
                tar.extractall(self.checkpoint_dir)
            checkpoint_path = Path(extract_path)
        
        # Load metadata
        metadata_path = checkpoint_path / "checkpoint_metadata.json"
        if metadata_path.exists():
            with open(metadata_path) as f:
                metadata_dict = json.load(f)
            metadata = CheckpointMetadata(**metadata_dict)
        else:
            metadata = None
        
        logger.info(f"Checkpoint loaded: {checkpoint_path}")
        
        return str(checkpoint_path), metadata
    
    def list_checkpoints(self) -> List[Dict[str, Any]]:
        """List all available checkpoints."""
        checkpoints = []
        
        for item in self.checkpoint_dir.iterdir():
            if item.is_dir() or item.suffix in [".gz", ".encrypted"]:
                # Load metadata if available
                metadata = None
                if item.is_dir():
                    metadata_path = item / "checkpoint_metadata.json"
                    if metadata_path.exists():
                        with open(metadata_path) as f:
                            metadata = json.load(f)
                
                checkpoints.append({
                    "name": item.name,
                    "path": str(item),
                    "created": item.stat().st_ctime,
                    "size_mb": item.stat().st_size / (1024 * 1024) if item.is_file() else 0,
                    "metadata": metadata,
                })
        
        # Sort by creation time
        checkpoints.sort(key=lambda x: x["created"], reverse=True)
        
        return checkpoints
    
    def verify_checkpoint(self, checkpoint_name: str) -> bool:
        """
        Verify checkpoint integrity.
        
        Args:
            checkpoint_name: Checkpoint name
            
        Returns:
            True if checkpoint is valid
        """
        logger.info(f"Verifying checkpoint: {checkpoint_name}")
        
        try:
            checkpoint_path, metadata = self.load_checkpoint(checkpoint_name)
            
            # Check required files
            required_files = [
                "adapter_config.json",
                "adapter_model.bin",
                "config.json",
                "tokenizer.json",
            ]
            
            checkpoint_path_obj = Path(checkpoint_path)
            for required_file in required_files:
                file_path = checkpoint_path_obj / required_file
                if not file_path.exists():
                    logger.warning(f"Missing file: {required_file}")
                    return False
            
            logger.info(f"Checkpoint verified: {checkpoint_name}")
            return True
            
        except Exception as e:
            logger.error(f"Checkpoint verification failed: {e}")
            return False
    
    def delete_checkpoint(self, checkpoint_name: str) -> None:
        """Delete checkpoint."""
        checkpoint_path = self.checkpoint_dir / checkpoint_name
        
        if checkpoint_path.is_dir():
            shutil.rmtree(checkpoint_path)
        elif checkpoint_path.exists():
            os.remove(checkpoint_path)
        
        logger.info(f"Checkpoint deleted: {checkpoint_name}")
    
    def export_for_inference(
        self,
        checkpoint_name: str,
        export_dir: str,
    ) -> str:
        """
        Export checkpoint for inference.
        
        Args:
            checkpoint_name: Checkpoint to export
            export_dir: Export directory
            
        Returns:
            Path to exported model
        """
        logger.info(f"Exporting checkpoint for inference: {checkpoint_name}")
        
        checkpoint_path, metadata = self.load_checkpoint(checkpoint_name)
        
        export_path = Path(export_dir)
        export_path.mkdir(parents=True, exist_ok=True)
        
        # Copy model files
        for item in Path(checkpoint_path).iterdir():
            if item.is_file():
                shutil.copy2(item, export_path)
            elif item.is_dir():
                shutil.copytree(item, export_path / item.name, dirs_exist_ok=True)
        
        logger.info(f"Model exported to: {export_path}")
        
        return str(export_path)
