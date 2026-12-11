"""Human review queue for ClinVar and CPIC changes."""

from .risk import score_diff

__all__ = ["score_diff"]
