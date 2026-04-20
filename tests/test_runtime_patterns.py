"""Tests for cornerstone.runtime.patterns (Issue #65)."""

from cornerstone.runtime.patterns import match_pattern


def test_match_pattern_flask_monolith():
    findings = {
        "language": "python",
        "frameworks": ["flask", "sqlalchemy"],
        "architecture_style": "monolithic",
    }
    pattern = match_pattern(findings)
    assert pattern is not None
    assert pattern["id"] == "flask-legacy-monolith"


def test_match_pattern_fastapi_stub():
    findings = {
        "language": "python",
        "frameworks": ["fastapi"],
        "architecture_style": "layered",
    }
    pattern = match_pattern(findings)
    assert pattern is not None
    assert pattern["id"] == "fastapi-modern-stub"


def test_match_pattern_no_match():
    findings = {
        "language": "rust",
        "frameworks": ["actix"],
        "architecture_style": "hexagonal",
    }
    pattern = match_pattern(findings)
    assert pattern is None


def test_match_pattern_partial_match_below_threshold():
    # Only language matches
    findings = {
        "language": "python",
        "frameworks": ["django"],
        "architecture_style": "microservices",
    }
    pattern = match_pattern(findings)
    assert pattern is None
