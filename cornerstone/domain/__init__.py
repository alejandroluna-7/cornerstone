"""Cornerstone domain layer — pure business logic (ADR-0091).

All modules here contain domain services with zero fastmcp/fastapi/sqlalchemy
imports. Side-effect extraction to outbound adapters is Phase 2 (future ADR).
"""
