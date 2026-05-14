"""Pattern matching library for legacy project archetypes (Issue #65)."""

from typing import Any


LEGACY_PATTERNS: list[dict[str, Any]] = [
    {
        "id": "flask-legacy-monolith",
        "description": "Standard Flask app with direct SQLAlchemy usage in routes",
        "criteria": {
            "language": "python",
            "frameworks": ["flask", "sqlalchemy"],
            "architecture_style": "monolithic",
        },
        "target_design": {
            "recommended_starter": "api",
            "suggested_steps": [
                "Extract domain entities from SQLAlchemy models",
                "Wrap routes in inbound adapters",
                "Move raw SQL to outbound repository adapters",
            ],
        },
    },
    {
        "id": "fastapi-modern-stub",
        "description": "Modern FastAPI app already following some separation",
        "criteria": {
            "language": "python",
            "frameworks": ["fastapi"],
            "architecture_style": "layered",
        },
        "target_design": {
            "recommended_starter": "api",
            "suggested_steps": [
                "Formalize port/adapter interfaces",
                "Integrate Cornerstone gates",
            ],
        },
    },
]


def _criterion_matches(key: str, value: Any, findings: dict[str, Any]) -> bool:
    if key == "frameworks":
        return all(f in findings.get("frameworks", []) for f in value)
    return findings.get(key) == value


def match_pattern(findings: dict[str, Any]) -> dict[str, Any] | None:
    """Match archaeology findings against known legacy patterns (>= 80% score)."""
    for pattern in LEGACY_PATTERNS:
        criteria: dict[str, Any] = pattern["criteria"]
        matches = sum(_criterion_matches(k, v, findings) for k, v in criteria.items())
        if matches / len(criteria) >= 0.8:
            return pattern
    return None
