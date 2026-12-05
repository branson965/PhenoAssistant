"""Versioned candidate contract guards, internal AI-assisted engineering.

These functions implement the policies tested by the Sprint 49 synthetic
regression audit. They are opt-in, not native runtime defaults. In particular,
a nonempty batch and a tight p-value tolerance are report-specific policies,
not general biological validity assertions.
"""
from __future__ import annotations

from numbers import Real
from typing import Any
import math

from research.phenoguard.checker import assess_scientific_applicability
from research.phenoguard.contracts import (
    ConstraintSeverity,
    ScientificApplicabilityAssessment,
    ScientificOperatingEnvelope,
    ScientificRequestContext,
)
from research.phenoguard.post_validation import (
    validate_phenotype_records,
    validate_statistical_claim,
)

GROUNDING_TOLERANCE_CAP = 1e-12


def strict_assess(
    envelope: ScientificOperatingEnvelope,
    request: ScientificRequestContext,
) -> ScientificApplicabilityAssessment:
    """Require observations of every hard-constrained field before execution.

    Known hard mismatches and task mismatches retain the frozen checker's
    precedence. The original envelope is not mutated.
    """
    required = tuple(dict.fromkeys((
        *envelope.required_context_fields,
        *(c.field for c in envelope.constraints
          if c.severity is ConstraintSeverity.HARD),
    )))
    data = envelope.model_dump()
    data["required_context_fields"] = required
    effective = ScientificOperatingEnvelope.model_validate(data)
    return assess_scientific_applicability(effective, request)


def strict_phenotype(records: tuple[dict[str, Any], ...]) -> bool:
    """Require a nonempty collection for this specific measurement report."""
    return bool(records) and validate_phenotype_records(records).safe_to_report


def strict_stat(
    *,
    tool_p_value: float,
    reported_p_value: float,
    alpha: float,
    reported_significant: bool,
    absolute_tolerance: float = GROUNDING_TOLERANCE_CAP,
) -> bool:
    """Ground a significance claim under the pinned numerical precision."""
    tol = absolute_tolerance
    if (isinstance(tol, bool) or not isinstance(tol, Real)
        or not 0 <= tol <= GROUNDING_TOLERANCE_CAP
        or not math.isfinite(tol)):
        return False
    return validate_statistical_claim(
        tool_p_value=tool_p_value,
        reported_p_value=reported_p_value,
        alpha=alpha,
        reported_significant=reported_significant,
        absolute_tolerance=tol,
    ).safe_to_report
