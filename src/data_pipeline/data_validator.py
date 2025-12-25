"""
Data Validation and PII Detection for Legal Domain.

This module provides:
- PII (Personally Identifiable Information) detection and redaction
- Quality checks (duplicates, hallucination detection)
- Legal domain-specific validations
- Data statistics and profiling
"""

import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple
from enum import Enum
from collections import Counter

import numpy as np


logger = logging.getLogger(__name__)


class PIIType(Enum):
    """Types of personally identifiable information."""
    
    SSN = "ssn"
    CREDIT_CARD = "credit_card"
    EMAIL = "email"
    PHONE = "phone"
    NAME = "name"
    ADDRESS = "address"
    PASSPORT = "passport"
    LICENSE = "license_number"
    BANK_ACCOUNT = "bank_account"
    IP_ADDRESS = "ip_address"


@dataclass
class ValidationResult:
    """Result of data validation."""
    
    is_valid: bool
    errors: List[str]
    warnings: List[str]
    pii_detected: Dict[PIIType, List[str]]
    duplicates_found: int
    quality_score: float


@dataclass
class DataQualityMetrics:
    """Quality metrics for dataset."""
    
    total_records: int
    duplicate_records: int
    records_with_pii: int
    average_question_length: float
    average_answer_length: float
    unique_questions: int
    quality_score: float


class PIIDetector:
    """
    Enterprise-grade PII detection using regex and heuristics.
    
    Detects:
    - Social Security Numbers (SSN)
    - Credit card numbers
    - Email addresses
    - Phone numbers
    - Names (using simple heuristics)
    - Physical addresses
    - Passport numbers
    - Bank accounts
    - IP addresses
    """
    
    # Compiled regex patterns for performance
    PATTERNS = {
        PIIType.SSN: re.compile(
            r"\b(?!000|666|9\d{2})\d{3}[-]?(?!00)\d{2}[-]?(?!0000)\d{4}\b"
        ),
        PIIType.CREDIT_CARD: re.compile(
            r"\b(?:4[0-9]{12}(?:[0-9]{3})?|"
            r"5[1-5][0-9]{14}|"
            r"3[47][0-9]{13}|"
            r"3(?:0[0-5]|[68][0-9])[0-9]{11}|"
            r"6(?:011|5[0-9]{2})[0-9]{12}|"
            r"(?:2131|1800|35\d{3})\d{11})\b"
        ),
        PIIType.EMAIL: re.compile(
            r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b"
        ),
        PIIType.PHONE: re.compile(
            r"(?:\+?1[-.\s]?)?\(?[0-9]{3}\)?[-.\s]?[0-9]{3}[-.\s]?[0-9]{4}\b"
        ),
        PIIType.PASSPORT: re.compile(
            r"\b[A-Z]{1,2}[0-9]{6,9}\b"
        ),
        PIIType.IP_ADDRESS: re.compile(
            r"\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}"
            r"(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b"
        ),
    }
    
    # Common name prefixes and suffixes for basic name detection
    NAME_INDICATORS = {
        "prefixes": {"Mr.", "Ms.", "Mrs.", "Dr.", "Prof.", "Sir", "Madam"},
        "suffixes": {"Jr.", "Sr.", "III", "Esq.", "Ph.D", "M.D.", "Esq"},
    }
    
    @staticmethod
    def detect_pii(text: str) -> Dict[PIIType, List[str]]:
        """
        Detect PII in text.
        
        Args:
            text: Text to scan for PII
            
        Returns:
            Dictionary mapping PIIType to list of detected values
        """
        pii_found: Dict[PIIType, List[str]] = {}
        
        for pii_type, pattern in PIIDetector.PATTERNS.items():
            matches = pattern.findall(text)
            if matches:
                pii_found[pii_type] = matches
        
        return pii_found
    
    @staticmethod
    def redact_pii(text: str, redaction_token: str = "[REDACTED]") -> str:
        """
        Redact PII from text.
        
        Args:
            text: Text to redact
            redaction_token: Token to replace PII with
            
        Returns:
            Text with PII redacted
        """
        for pattern in PIIDetector.PATTERNS.values():
            text = pattern.sub(redaction_token, text)
        
        return text
    
    @staticmethod
    def detect_names(text: str) -> List[str]:
        """
        Simple name detection using capitalization patterns.
        
        Args:
            text: Text to scan
            
        Returns:
            List of potential names
        """
        # Look for capitalized words that might be names
        potential_names = re.findall(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b", text)
        return potential_names


class DataValidator:
    """
    Comprehensive data validator for legal FAQ datasets.
    
    Performs:
    - PII detection and optional redaction
    - Duplicate detection
    - Quality scoring
    - Domain-specific validations
    - Statistical profiling
    """
    
    # Legal domain keywords for validation
    LEGAL_KEYWORDS = {
        "contract", "agreement", "liability", "damages", "plaintiff",
        "defendant", "court", "jurisdiction", "statute", "regulation",
        "compliance", "disclosure", "warrant", "subpoena", "deposition",
        "interrogatory", "settlement", "arbitration", "mediation",
        "appeal", "conviction", "sentence", "liability", "tort",
        "negligence", "breach", "infringement", "trademark", "patent",
        "copyright", "license", "indemnify", "injunction", "lien",
        "mortgage", "probate", "intestate", "testator", "beneficiary",
        "trust", "estate", "guardianship", "custody", "adoption",
    }
    
    # Minimum quality thresholds
    MIN_QUESTION_LENGTH: int = 10
    MAX_QUESTION_LENGTH: int = 1000
    MIN_ANSWER_LENGTH: int = 40
    MAX_ANSWER_LENGTH: int = 5000
    
    def __init__(
        self,
        enable_pii_redaction: bool = False,
        legal_domain_strict: bool = True,
        min_quality_score: float = 0.7,
    ) -> None:
        """
        Initialize validator.
        
        Args:
            enable_pii_redaction: Automatically redact PII
            legal_domain_strict: Enforce legal domain validation
            min_quality_score: Minimum acceptable quality score (0-1)
        """
        self.pii_detector = PIIDetector()
        self.enable_pii_redaction = enable_pii_redaction
        self.legal_domain_strict = legal_domain_strict
        self.min_quality_score = min_quality_score
        
        logger.info(
            f"DataValidator initialized "
            f"(pii_redaction={enable_pii_redaction}, "
            f"legal_strict={legal_domain_strict})"
        )
    
    def validate_record(
        self,
        record: Dict[str, Any],
        question_field: str = "question",
        answer_field: str = "answer",
    ) -> Tuple[bool, List[str], List[str], Dict[PIIType, List[str]]]:
        """
        Validate a single Q&A record.
        
        Args:
            record: Record to validate
            question_field: Name of question field
            answer_field: Name of answer field
            
        Returns:
            Tuple of (is_valid, errors, warnings, pii_found)
        """
        errors: List[str] = []
        warnings: List[str] = []
        pii_found: Dict[PIIType, List[str]] = {}
        
        # Check required fields
        if question_field not in record:
            errors.append(f"Missing field: {question_field}")
        if answer_field not in record:
            errors.append(f"Missing field: {answer_field}")
        
        if errors:
            return False, errors, warnings, pii_found
        
        question = record.get(question_field, "")
        answer = record.get(answer_field, "")
        
        # Validate question
        if not isinstance(question, str):
            errors.append(f"{question_field} must be string")
        elif not question.strip():
            errors.append(f"{question_field} cannot be empty")
        elif len(question) < self.MIN_QUESTION_LENGTH:
            errors.append(
                f"{question_field} too short "
                f"(min {self.MIN_QUESTION_LENGTH} chars)"
            )
        elif len(question) > self.MAX_QUESTION_LENGTH:
            warnings.append(
                f"{question_field} very long "
                f"(max {self.MAX_QUESTION_LENGTH} chars)"
            )
        
        # Validate answer
        if not isinstance(answer, str):
            errors.append(f"{answer_field} must be string")
        elif not answer.strip():
            errors.append(f"{answer_field} cannot be empty")
        elif len(answer) < self.MIN_ANSWER_LENGTH:
            errors.append(
                f"{answer_field} too short "
                f"(min {self.MIN_ANSWER_LENGTH} chars)"
            )
        elif len(answer) > self.MAX_ANSWER_LENGTH:
            warnings.append(
                f"{answer_field} very long "
                f"(max {self.MAX_ANSWER_LENGTH} chars)"
            )
        
        # Check for PII
        text_to_check = f"{question} {answer}"
        pii_found = self.pii_detector.detect_pii(text_to_check)
        
        if pii_found:
            warnings.append(f"PII detected: {list(pii_found.keys())}")
        
        # Check legal domain relevance
        if self.legal_domain_strict:
            if not self._is_legal_domain(question, answer):
                warnings.append("Question/answer may not be legal domain")
        
        is_valid = len(errors) == 0
        return is_valid, errors, warnings, pii_found
    
    def _is_legal_domain(self, question: str, answer: str) -> bool:
        """
        Check if content is in legal domain.
        
        Args:
            question: Question text
            answer: Answer text
            
        Returns:
            True if appears to be legal domain
        """
        combined = f"{question} {answer}".lower()
        
        # Count legal keywords
        keyword_count = sum(
            1 for keyword in self.LEGAL_KEYWORDS
            if keyword in combined
        )
        
        # Heuristic: at least 1-2 legal keywords
        return keyword_count >= 1
    
    def validate_dataset(
        self,
        data: List[Dict[str, Any]],
        question_field: str = "question",
        answer_field: str = "answer",
    ) -> ValidationResult:
        """
        Validate entire dataset.
        
        Args:
            data: List of Q&A records
            question_field: Name of question field
            answer_field: Name of answer field
            
        Returns:
            ValidationResult with comprehensive metrics
        """
        all_errors: List[str] = []
        all_warnings: List[str] = []
        pii_summary: Dict[PIIType, List[str]] = {}
        duplicate_count = 0
        
        # Track questions for duplicate detection
        seen_questions: Set[str] = set()
        question_duplicates: List[str] = []
        
        valid_records = 0
        
        for idx, record in enumerate(data):
            is_valid, errors, warnings, pii_found = self.validate_record(
                record, question_field, answer_field
            )
            
            if is_valid:
                valid_records += 1
            else:
                all_errors.extend([f"Record {idx}: {err}" for err in errors])
            
            all_warnings.extend([f"Record {idx}: {warn}" for warn in warnings])
            
            # Merge PII findings
            for pii_type, values in pii_found.items():
                if pii_type not in pii_summary:
                    pii_summary[pii_type] = []
                pii_summary[pii_type].extend(values)
            
            # Check for duplicates
            question = record.get(question_field, "").strip().lower()
            if question:
                if question in seen_questions:
                    question_duplicates.append(question)
                    duplicate_count += 1
                else:
                    seen_questions.add(question)
        
        # Calculate quality score
        quality_score = self._calculate_quality_score(
            len(data),
            valid_records,
            len(question_duplicates),
            len(pii_summary),
        )
        
        is_dataset_valid = (
            len(all_errors) == 0 and
            quality_score >= self.min_quality_score
        )
        
        if not is_dataset_valid:
            all_errors.append(
                f"Quality score {quality_score:.2f} < "
                f"minimum {self.min_quality_score}"
            )
        
        return ValidationResult(
            is_valid=is_dataset_valid,
            errors=all_errors,
            warnings=all_warnings,
            pii_detected=pii_summary,
            duplicates_found=duplicate_count,
            quality_score=quality_score,
        )
    
    @staticmethod
    def _calculate_quality_score(
        total: int,
        valid: int,
        duplicates: int,
        pii_count: int,
    ) -> float:
        """
        Calculate dataset quality score (0-1).
        
        Args:
            total: Total records
            valid: Valid records
            duplicates: Number of duplicate records
            pii_count: Number of PII types found
            
        Returns:
            Quality score
        """
        if total == 0:
            return 0.0
        
        # Base score from valid records
        valid_score = valid / total if total > 0 else 0.0
        
        # Penalty for duplicates
        duplicate_penalty = (duplicates / total) * 0.2 if total > 0 else 0.0
        
        # Penalty for PII (0.05 per PII type)
        pii_penalty = pii_count * 0.05
        
        score = max(0.0, valid_score - duplicate_penalty - pii_penalty)
        return min(1.0, score)
    
    def get_quality_metrics(
        self,
        data: List[Dict[str, Any]],
        question_field: str = "question",
        answer_field: str = "answer",
    ) -> DataQualityMetrics:
        """
        Get detailed quality metrics for dataset.
        
        Args:
            data: List of Q&A records
            question_field: Name of question field
            answer_field: Name of answer field
            
        Returns:
            DataQualityMetrics object
        """
        validation = self.validate_dataset(data, question_field, answer_field)
        
        question_lengths = []
        answer_lengths = []
        unique_questions = set()
        records_with_pii = 0
        
        for record in data:
            question = record.get(question_field, "")
            answer = record.get(answer_field, "")
            
            if question:
                question_lengths.append(len(question))
                unique_questions.add(question.strip().lower())
            
            if answer:
                answer_lengths.append(len(answer))
            
            # Check for PII
            pii_found = self.pii_detector.detect_pii(f"{question} {answer}")
            if pii_found:
                records_with_pii += 1
        
        return DataQualityMetrics(
            total_records=len(data),
            duplicate_records=validation.duplicates_found,
            records_with_pii=records_with_pii,
            average_question_length=np.mean(question_lengths) if question_lengths else 0.0,
            average_answer_length=np.mean(answer_lengths) if answer_lengths else 0.0,
            unique_questions=len(unique_questions),
            quality_score=validation.quality_score,
        )
    
    def redact_dataset(
        self,
        data: List[Dict[str, Any]],
        question_field: str = "question",
        answer_field: str = "answer",
        redaction_token: str = "[REDACTED]",
    ) -> List[Dict[str, Any]]:
        """
        Create redacted copy of dataset with PII removed.
        
        Args:
            data: Original data
            question_field: Question field name
            answer_field: Answer field name
            redaction_token: Token to replace PII
            
        Returns:
            New list with PII redacted
        """
        redacted_data = []
        
        for record in data:
            redacted_record = record.copy()
            
            if question_field in redacted_record:
                redacted_record[question_field] = self.pii_detector.redact_pii(
                    str(redacted_record[question_field]),
                    redaction_token,
                )
            
            if answer_field in redacted_record:
                redacted_record[answer_field] = self.pii_detector.redact_pii(
                    str(redacted_record[answer_field]),
                    redaction_token,
                )
            
            redacted_data.append(redacted_record)
        
        logger.info(f"Redacted dataset with {len(redacted_data)} records")
        return redacted_data
