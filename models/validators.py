"""
Data validators for Whoop API responses.
"""

from typing import Any, Dict


def validate_score_state(score_state: str) -> bool:
    """Validate score state value."""
    valid_states = ["SCORED", "PENDING_SCORE", "UNSCORABLE"]
    return score_state in valid_states


def validate_recovery_score(score: int) -> bool:
    """Validate recovery score is in 0-100 range."""
    return 0 <= score <= 100


def validate_strain(strain: float) -> bool:
    """Validate strain is in 0-21 range (Borg Scale)."""
    return 0 <= strain <= 21


def validate_percentage(value: float) -> bool:
    """Validate percentage is in 0-100 range."""
    return 0 <= value <= 100


def has_score_data(data: Dict[str, Any]) -> bool:
    """
    Check if API response has valid score data.

    Args:
        data: API response dictionary

    Returns:
        True if score_state is SCORED and score object exists
    """
    return (
        data.get("score_state") == "SCORED"
        and data.get("score") is not None
    )


def is_pending_score(data: Dict[str, Any]) -> bool:
    """Check if data is pending scoring."""
    return data.get("score_state") == "PENDING_SCORE"


def is_unscorable(data: Dict[str, Any]) -> bool:
    """Check if data is unscorable."""
    return data.get("score_state") == "UNSCORABLE"
