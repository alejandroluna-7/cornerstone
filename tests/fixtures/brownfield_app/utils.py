"""Utility functions for the legacy brownfield app."""


def greet(name: str) -> str:
    return f"Hello, {name}!"


def divide(a, b):
    return a / b  # no error handling — intentional brownfield code smell
