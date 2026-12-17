"""Core exception types for the AML engine."""

from __future__ import annotations


class AMLError(Exception):
    """Base exception for AML engine errors."""


class ConfigurationError(AMLError):
    """Raised when configuration is missing or invalid."""


class ValidationError(AMLError):
    """Raised when input data fails validation."""


class IngestionError(AMLError):
    """Raised when source data cannot be ingested."""


class DetectionError(AMLError):
    """Raised when rule evaluation fails."""


class PersistenceError(AMLError):
    """Raised when a persistence operation fails."""


class AuthenticationError(AMLError):
    """Raised when authentication or authorization fails."""
