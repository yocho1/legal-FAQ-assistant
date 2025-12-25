#!/usr/bin/env python3
"""
Compliance Layer - Add legal disclaimers and confidence scoring to responses.

Provides:
- Response validation for legal domain
- Confidence scoring (0.0-1.0)
- Automatic disclaimer injection
- Citation tracking
- Domain-specific validation
- Audit trail generation

Usage:
    from src.inference.compliance_layer import (
        ComplianceValidator, 
        DisclaimerInjector,
        ConfidenceScorer,
    )
    
    validator = ComplianceValidator()
    validation = validator.validate_response(
        text="A contract requires...",
        domain="contract_law",
    )
    
    injector = DisclaimerInjector()
    safe_response = injector.add_disclaimer(
        text=validation.response_text,
        confidence_score=0.85,
    )
"""

import logging
import re
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

logger = logging.getLogger(__name__)


class LegalDomain(Enum):
    """Legal domain categories."""

    CONTRACT_LAW = "contract_law"
    INTELLECTUAL_PROPERTY = "intellectual_property"
    EMPLOYMENT_LAW = "employment_law"
    CORPORATE_LAW = "corporate_law"
    LITIGATION = "litigation"
    TAX_LAW = "tax_law"
    REAL_ESTATE = "real_estate"
    GENERAL = "general"


@dataclass
class ComplianceMetadata:
    """Metadata for compliance validation."""

    is_valid: bool
    has_warning: bool
    confidence_score: float
    domain: LegalDomain
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.utcnow().isoformat())

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "is_valid": self.is_valid,
            "has_warning": self.has_warning,
            "confidence_score": self.confidence_score,
            "domain": self.domain.value,
            "issues": self.issues,
            "warnings": self.warnings,
            "timestamp": self.timestamp,
        }


@dataclass
class Citation:
    """Legal citation or reference."""

    text: str
    source_type: str  # "statute", "case", "regulation", "precedent"
    jurisdiction: Optional[str] = None
    url: Optional[str] = None
    confidence: float = 0.5

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "text": self.text,
            "source_type": self.source_type,
            "jurisdiction": self.jurisdiction,
            "url": self.url,
            "confidence": self.confidence,
        }


class ComplianceValidator:
    """Validate legal domain response quality."""

    def __init__(self):
        """Initialize validator."""
        self.legal_keywords = {
            LegalDomain.CONTRACT_LAW: [
                "contract",
                "agreement",
                "offer",
                "acceptance",
                "consideration",
                "breach",
                "damages",
            ],
            LegalDomain.INTELLECTUAL_PROPERTY: [
                "patent",
                "copyright",
                "trademark",
                "intellectual property",
                "infringement",
                "license",
            ],
            LegalDomain.EMPLOYMENT_LAW: [
                "employment",
                "employee",
                "employer",
                "discrimination",
                "harassment",
                "wage",
                "termination",
            ],
            LegalDomain.CORPORATE_LAW: [
                "corporation",
                "board",
                "shareholder",
                "merger",
                "acquisition",
                "liability",
            ],
            LegalDomain.LITIGATION: [
                "lawsuit",
                "trial",
                "evidence",
                "testimony",
                "discovery",
                "judgment",
            ],
            LegalDomain.TAX_LAW: [
                "tax",
                "deduction",
                "income",
                "filing",
                "audit",
                "compliance",
            ],
            LegalDomain.REAL_ESTATE: [
                "property",
                "deed",
                "mortgage",
                "lease",
                "title",
                "conveyance",
            ],
        }

    def validate_response(
        self,
        text: str,
        domain: Optional[str] = None,
        min_length: int = 50,
        max_length: int = 2000,
    ) -> ComplianceMetadata:
        """Validate response for legal domain appropriateness.

        Args:
            text: Generated response text
            domain: Legal domain (or auto-detect)
            min_length: Minimum response length
            max_length: Maximum response length

        Returns:
            ComplianceMetadata with validation results
        """
        issues = []
        warnings = []

        # Check length
        if len(text) < min_length:
            issues.append(f"Response too short (< {min_length} chars)")

        if len(text) > max_length:
            warnings.append(f"Response may be too long (> {max_length} chars)")

        # Detect domain if not provided
        detected_domain = self._detect_domain(text) if domain is None else domain

        try:
            legal_domain = LegalDomain(detected_domain)
        except ValueError:
            legal_domain = LegalDomain.GENERAL
            warnings.append(f"Unknown domain: {domain}")

        # Check for legal terminology
        keywords = self.legal_keywords.get(legal_domain, [])
        found_keywords = [kw for kw in keywords if kw.lower() in text.lower()]

        if not found_keywords and legal_domain != LegalDomain.GENERAL:
            warnings.append(
                f"Few legal terms found for {legal_domain.value}"
            )

        # Check for undefined assertions
        undefined_patterns = [
            r"(?:it is|they are|this is)\s+(?:unclear|unknown|uncertain)",
            r"(?:no one knows?|unclear|uncertain|hard to say)",
        ]

        for pattern in undefined_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                warnings.append("Response contains undefined assertions")
                break

        # Calculate confidence score
        confidence = self._calculate_confidence(
            text,
            len(found_keywords),
            len(keywords),
            legal_domain,
        )

        is_valid = len(issues) == 0
        has_warning = len(warnings) > 0

        return ComplianceMetadata(
            is_valid=is_valid,
            has_warning=has_warning,
            confidence_score=confidence,
            domain=legal_domain,
            issues=issues,
            warnings=warnings,
        )

    def _detect_domain(self, text: str) -> str:
        """Detect legal domain from text.

        Args:
            text: Text to analyze

        Returns:
            Domain string (LegalDomain enum value)
        """
        text_lower = text.lower()
        scores = {}

        for domain, keywords in self.legal_keywords.items():
            score = sum(text_lower.count(kw.lower()) for kw in keywords)
            if score > 0:
                scores[domain] = score

        if not scores:
            return LegalDomain.GENERAL.value

        best_domain = max(scores, key=scores.get)
        return best_domain.value

    def _calculate_confidence(
        self,
        text: str,
        found_keywords: int,
        total_keywords: int,
        domain: LegalDomain,
    ) -> float:
        """Calculate confidence score for response.

        Args:
            text: Response text
            found_keywords: Number of domain keywords found
            total_keywords: Total domain keywords available
            domain: Detected domain

        Returns:
            Confidence score (0.0-1.0)
        """
        # Base score from keyword coverage
        keyword_score = (
            (found_keywords / total_keywords) if total_keywords > 0 else 0.5
        )

        # Length penalty (too short = low confidence)
        length_score = min(len(text) / 500, 1.0)

        # Domain penalty (GENERAL domain = lower confidence)
        domain_score = 0.7 if domain == LegalDomain.GENERAL else 1.0

        # Combined score
        confidence = (
            keyword_score * 0.4 + length_score * 0.3 + domain_score * 0.3
        )

        return min(max(confidence, 0.0), 1.0)


class DisclaimerInjector:
    """Inject legal disclaimers into responses."""

    # Standard disclaimers
    STANDARD_DISCLAIMER = (
        "⚠️ DISCLAIMER: This is not legal advice. "
        "This information is provided for educational purposes only. "
        "Please consult with a qualified attorney for legal advice."
    )

    LOW_CONFIDENCE_DISCLAIMER = (
        "⚠️ WARNING: This response has low confidence. "
        "The information may be incomplete or inaccurate. "
        "Please consult with a qualified attorney before taking action."
    )

    GENERAL_DOMAIN_DISCLAIMER = (
        "⚠️ NOTE: This response covers general legal concepts. "
        "Your specific situation may require specialized legal expertise. "
        "Consult with a qualified attorney for advice on your case."
    )

    def add_disclaimer(
        self,
        text: str,
        confidence_score: float = 0.5,
        domain: Optional[LegalDomain] = None,
        jurisdiction: str = "US",
    ) -> str:
        """Add appropriate disclaimer to response.

        Args:
            text: Generated response text
            confidence_score: Confidence score (0.0-1.0)
            domain: Legal domain
            jurisdiction: Legal jurisdiction

        Returns:
            Text with appropriate disclaimer prepended
        """
        disclaimers = [self.STANDARD_DISCLAIMER]

        # Add confidence-based disclaimer
        if confidence_score < 0.5:
            disclaimers.append(self.LOW_CONFIDENCE_DISCLAIMER)

        # Add domain-based disclaimer
        if domain == LegalDomain.GENERAL:
            disclaimers.append(self.GENERAL_DOMAIN_DISCLAIMER)

        # Combine disclaimers
        full_disclaimer = "\n\n".join(disclaimers)

        # Prepend to response
        return f"{full_disclaimer}\n\n{text}"

    def add_jurisdiction_notice(
        self,
        text: str,
        jurisdiction: str = "US",
    ) -> str:
        """Add jurisdiction notice to response.

        Args:
            text: Response text
            jurisdiction: Legal jurisdiction

        Returns:
            Text with jurisdiction notice appended
        """
        notice = (
            f"\n\n📍 JURISDICTION NOTICE: This response is based on "
            f"{jurisdiction} law. Laws vary by jurisdiction. "
            f"Verify applicability in your location."
        )
        return text + notice


class ConfidenceScorer:
    """Calculate confidence scores for responses."""

    def __init__(self):
        """Initialize scorer."""
        self.uncertainty_words = {
            "may",
            "might",
            "could",
            "possibly",
            "perhaps",
            "probably",
            "likely",
            "allegedly",
        }
        self.certainty_words = {
            "must",
            "shall",
            "will",
            "is",
            "are",
            "requires",
            "mandates",
        }

    def score_response(
        self,
        text: str,
        query_relevance: float = 0.8,
        domain_relevance: float = 0.75,
    ) -> float:
        """Calculate overall confidence score.

        Args:
            text: Response text
            query_relevance: How well response answers query (0-1)
            domain_relevance: How relevant to legal domain (0-1)

        Returns:
            Confidence score (0.0-1.0)
        """
        # Count uncertainty vs certainty words
        uncertainty_count = sum(
            text.lower().count(word) for word in self.uncertainty_words
        )
        certainty_count = sum(
            text.lower().count(word) for word in self.certainty_words
        )

        # Calculate word-based confidence
        total_certainty = uncertainty_count + certainty_count
        if total_certainty == 0:
            word_confidence = 0.5
        else:
            word_confidence = certainty_count / total_certainty

        # Check for disclaimers or caveats
        has_caveat = any(
            phrase in text.lower()
            for phrase in ["however", "but", "on the other hand", "depending on"]
        )
        caveat_penalty = 0.1 if has_caveat else 0.0

        # Calculate overall confidence
        confidence = (
            word_confidence * 0.3
            + query_relevance * 0.35
            + domain_relevance * 0.35
            - caveat_penalty
        )

        return min(max(confidence, 0.0), 1.0)

    def get_confidence_label(self, score: float) -> str:
        """Get human-readable confidence label.

        Args:
            score: Confidence score (0.0-1.0)

        Returns:
            Label string
        """
        if score >= 0.8:
            return "🟢 High confidence"
        elif score >= 0.6:
            return "🟡 Medium confidence"
        elif score >= 0.4:
            return "🟠 Low confidence"
        else:
            return "🔴 Very low confidence"


@dataclass
class ComplianceReport:
    """Report on compliance validation and scoring."""

    response_text: str
    validation: ComplianceMetadata
    confidence_score: float
    disclaimer_injected: bool
    citations: list[Citation] = field(default_factory=list)
    audit_log: str = ""

    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            "response_text": self.response_text,
            "validation": self.validation.to_dict(),
            "confidence_score": self.confidence_score,
            "disclaimer_injected": self.disclaimer_injected,
            "citations": [c.to_dict() for c in self.citations],
            "audit_log": self.audit_log,
        }
