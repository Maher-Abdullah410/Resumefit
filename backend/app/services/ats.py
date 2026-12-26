"""Compatibility wrapper exporting analyze_resume from ats_scoring_service."""
from app.services.ats_scoring_service import analyze_resume, compute_improvement_potential, score_verdict

__all__ = ["analyze_resume", "compute_improvement_potential", "score_verdict"]
