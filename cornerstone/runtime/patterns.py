"""Pattern matching library for legacy project archetypes (Issue #65)."""

from typing import Any


LEGACY_PATTERNS = [
    {
        "id": "flask-legacy-monolith",
        "description": "Standard Flask app with direct SQLALchemy usage in routes",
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
            ]
        }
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
            ]
        }
    }
]


def match_pattern(findings: dict[str, Any]) -> dict[str, Any] | None:
    """
    Attempt to match archaeology findings against known legacy patterns.
    Returns the pattern if a high-confidence match is found (>= 80%).
    """
    for pattern in LEGACY_PATTERNS:
        criteria = pattern["criteria"]
        matches = 0
        total = len(criteria)

        for key, value in criteria.items():
            if key == "frameworks":
                # Check if at least one framework matches
                if any(f in findings.get("frameworks", []) for f in value):
                    matches += 1
            elif findings.get(key) == value:
                matches += 1

        score = matches / total
        if score >= 0.8:
            return pattern

    return None
