"""
Core functionality for DEI Extractor.

This module contains the main business logic for PDF extraction and data filtering.
"""

from .filter import FilterEkatharistikos
from .unified_extractor import DEIUnifiedExtractor

__all__ = ["DEIUnifiedExtractor", "FilterEkatharistikos"]
