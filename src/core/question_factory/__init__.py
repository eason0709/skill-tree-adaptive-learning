"""Question Factory package.

This package turns skill specs, question-type templates, and source materials into
validated candidate questions. It is intentionally separate from the learning UI
so question production can scale without manually writing each question.
"""

from .generator import generate_drafts, build_generation_prompt
from .validator import validate_question, validate_questions
from .deduplicator import find_duplicate_risks
from .coverage import build_coverage_report
from .importer import import_validated_questions

__all__ = [
    "generate_drafts",
    "build_generation_prompt",
    "validate_question",
    "validate_questions",
    "find_duplicate_risks",
    "build_coverage_report",
    "import_validated_questions",
]
