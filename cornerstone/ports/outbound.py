"""Outbound port protocols for the Cornerstone CLI domain (ADR-0091). # [skip-adr]

These Protocol classes define the contracts between domain services and
concrete outbound adapters (git, filesystem, http, process, template engine).

Phase 1: protocols are defined here as documentation and type contracts.
Phase 2 (future ADR): domain services will receive adapters via injection,
enabling unit tests with stub implementations.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, runtime_checkable


@runtime_checkable
class GitPort(Protocol):
    """Contract for git operations used by domain services."""

    def clone_or_update(self, repo_url: str, dest: Path, depth: int = 1) -> None: ...
    def sparse_checkout(self, repo_dir: Path, paths: list[str]) -> None: ...
    def current_branch(self, repo_dir: Path) -> str: ...
    def tags(self, repo_dir: Path) -> list[str]: ...

    # Extended methods for Phase 2 initialization and management
    def init(self, repo_dir: Path) -> None: ...
    def add_all(self, repo_dir: Path) -> None: ...
    def config_get(self, repo_dir: Path, key: str) -> str | None: ...
    def config_set(self, repo_dir: Path, key: str, value: str) -> None: ...
    def commit(self, repo_dir: Path, message: str) -> None: ...


@runtime_checkable
class GitHubCliPort(Protocol):
    """Contract for GitHub CLI operations used by domain services."""

    def is_authenticated(self) -> bool: ...

    def create_repo(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        repo_dir: Path,
        name: str,
        private: bool = True,
        source: str = ".",
        remote: str = "origin",
        push: bool = True,
    ) -> None: ...


@runtime_checkable
class FileSystemPort(Protocol):
    """Contract for filesystem operations used by domain services."""

    def read_text(self, path: Path) -> str: ...
    def write_text(self, path: Path, content: str) -> None: ...
    def copy_tree(self, src: Path, dst: Path) -> None: ...
    def exists(self, path: Path) -> bool: ...
    def list_dir(self, path: Path) -> list[Path]: ...


@runtime_checkable
class HttpPort(Protocol):
    """Contract for HTTP calls used by domain services (telemetry, health, download)."""

    def post_json(self, url: str, payload: dict, timeout: int = 5) -> int: ...
    def get_status(self, url: str, timeout: int = 5) -> int: ...

    # Extended methods for generic querying and asset downloading
    def get_json(
        self, url: str, headers: dict | None = None, timeout: int = 5
    ) -> dict: ...
    def download(self, url: str, dest_path: Path, timeout: int = 15) -> None: ...


@runtime_checkable
class ProcessPort(Protocol):
    """Contract for subprocess execution (non-git) used by domain services."""

    def run(self, cmd: list[str], cwd: Path | None = None) -> tuple[int, str, str]: ...


@runtime_checkable
class TemplateEnginePort(Protocol):
    """Contract for cookiecutter-based project generation."""

    def generate(
        self,
        template_dir: Path,
        extra_context: dict,
        output_dir: Path,
        no_input: bool = True,
    ) -> Path: ...
