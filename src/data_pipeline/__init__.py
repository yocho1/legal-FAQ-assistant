"""
Data Pipeline Module for Enterprise Legal FAQ Assistant.

This module provides secure, encrypted data loading and validation for
legal domain fine-tuning data. Implements AES-256 encryption, PII detection,
and comprehensive quality checks.
"""

__version__ = "1.0.0"
__author__ = "Legal AI Security Team"
__all__ = ["SecureDataLoader", "DataValidator"]

from .secure_data_loader import SecureDataLoader
from .data_validator import DataValidator

__all__ = ["SecureDataLoader", "DataValidator"]
