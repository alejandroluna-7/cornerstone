"""Concrete implementations of outbound ports for the Cornerstone CLI (ADR-0091). # [skip-adr]

These adapter classes implement the outbound port protocols defined in cornerstone.ports.outbound.
They encapsulate low-level side effects (subprocesses, urllib network, disk writes, and template rendering)
entirely within the infrastructure adapter layer, providing clean separation and security controls.
"""

from __future__ import annotations

import json
import shutil
import subprocess  # nosec B404
import urllib.request
import urllib.error
from pathlib import Path

from cornerstone.ports.outbound import (
    GitPort,
    GitHubCliPort,
    HttpPort,
    ProcessPort,
    TemplateEnginePort,
)


class SubprocessProcessAdapter(ProcessPort):
    """Executes external processes securely using absolute binary resolution."""

    def run(self, cmd: list[str], cwd: Path | None = None) -> tuple[int, str, str]:
        if not cmd:
            raise ValueError("Empty command list")

        exe = shutil.which(cmd[0])
        if not exe:
            raise FileNotFoundError(f"Executable '{cmd[0]}' not found in PATH")

        full_cmd = [exe] + cmd[1:]
        res = subprocess.run(  # nosec B603
            full_cmd,
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            check=False,  # Return codes are passed up to the caller to handle
        )
        return res.returncode, res.stdout, res.stderr


class SubprocessGitAdapter(GitPort):
    """Executes standard git commands securely using absolute binary resolution."""

    def _get_git(self) -> str:
        git_bin = shutil.which("git")
        if not git_bin:
            raise FileNotFoundError("Git executable 'git' not found in PATH")
        return git_bin

    def clone_or_update(self, repo_url: str, dest: Path, depth: int = 1) -> None:
        cmd = [self._get_git(), "clone", f"--depth={depth}", repo_url, str(dest)]
        subprocess.run(cmd, check=True)  # nosec B603

    def sparse_checkout(self, repo_dir: Path, paths: list[str]) -> None:
        git = self._get_git()
        subprocess.run(
            [git, "sparse-checkout", "set"] + paths, cwd=str(repo_dir), check=True
        )  # nosec B603

    def current_branch(self, repo_dir: Path) -> str:
        res = subprocess.run(  # nosec B603
            [self._get_git(), "rev-parse", "--abbrev-ref", "HEAD"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            check=True,
        )
        return res.stdout.strip()

    def tags(self, repo_dir: Path) -> list[str]:
        res = subprocess.run(  # nosec B603
            [self._get_git(), "tag", "-l"],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            check=True,
        )
        return [line.strip() for line in res.stdout.splitlines() if line.strip()]

    def init(self, repo_dir: Path) -> None:
        subprocess.run([self._get_git(), "init"], cwd=str(repo_dir), check=True)  # nosec B603

    def add_all(self, repo_dir: Path) -> None:
        subprocess.run([self._get_git(), "add", "."], cwd=str(repo_dir), check=True)  # nosec B603

    def config_get(self, repo_dir: Path, key: str) -> str | None:
        res = subprocess.run(  # nosec B603
            [self._get_git(), "config", key],
            cwd=str(repo_dir),
            capture_output=True,
            text=True,
            check=False,
        )
        if res.returncode != 0:
            return None
        return res.stdout.strip()

    def config_set(self, repo_dir: Path, key: str, value: str) -> None:
        subprocess.run(  # nosec B603
            [self._get_git(), "config", key, value],
            cwd=str(repo_dir),
            check=True,
        )

    def commit(self, repo_dir: Path, message: str) -> None:
        subprocess.run(  # nosec B603
            [self._get_git(), "commit", "-m", message],
            cwd=str(repo_dir),
            check=True,
        )


class SubprocessGitHubCliAdapter(GitHubCliPort):
    """Executes GitHub CLI operations securely using absolute binary resolution."""

    def _get_gh(self) -> str:
        gh_bin = shutil.which("gh")
        if not gh_bin:
            raise FileNotFoundError("GitHub CLI 'gh' not found in PATH")
        return gh_bin

    def is_authenticated(self) -> bool:
        res = subprocess.run(  # nosec B603
            [self._get_gh(), "auth", "status"],
            capture_output=True,
            check=False,
        )
        return res.returncode == 0

    def create_repo(  # pylint: disable=too-many-arguments,too-many-positional-arguments
        self,
        repo_dir: Path,
        name: str,
        private: bool = True,
        source: str = ".",
        remote: str = "origin",
        push: bool = True,
    ) -> None:
        cmd = [self._get_gh(), "repo", "create", name]
        if private:
            cmd.append("--private")
        if source:
            cmd.append(f"--source={source}")
        if remote:
            cmd.append(f"--remote={remote}")
        if push:
            cmd.append("--push")
        subprocess.run(cmd, cwd=str(repo_dir), check=True)  # nosec B603


class UrllibHttpAdapter(HttpPort):
    """Executes HTTP requests securely via urllib with strict URL scheme validation (SSRF mitigation)."""

    def _validate_url(self, url: str) -> None:
        if not (url.startswith("http://") or url.startswith("https://")):
            raise ValueError(
                f"Forbidden URL scheme: {url!r}. Only HTTP/HTTPS protocols are permitted."
            )

    def post_json(self, url: str, payload: dict, timeout: int = 5) -> int:
        self._validate_url(url)
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
                _ = resp.read()  # Consume body to fill block and close stream safely
                return resp.status
        except urllib.error.HTTPError as e:
            return e.code
        except urllib.error.URLError:
            return 500

    def get_status(self, url: str, timeout: int = 5) -> int:
        self._validate_url(url)
        try:
            with urllib.request.urlopen(url, timeout=timeout) as resp:  # nosec B310
                _ = resp.read()  # Consume stream
                return resp.status
        except urllib.error.HTTPError as e:
            return e.code
        except urllib.error.URLError:
            return 500

    def get_json(self, url: str, headers: dict | None = None, timeout: int = 5) -> dict:
        self._validate_url(url)
        req = urllib.request.Request(url, headers=headers or {})
        with urllib.request.urlopen(req, timeout=timeout) as resp:  # nosec B310
            return json.loads(resp.read().decode("utf-8"))

    def download(self, url: str, dest_path: Path, timeout: int = 15) -> None:
        self._validate_url(url)
        urllib.request.urlretrieve(url, str(dest_path))  # nosec B310


class CookiecutterTemplateEngineAdapter(TemplateEnginePort):
    """Generates projects using cookiecutter."""

    def generate(
        self,
        template_dir: Path,
        extra_context: dict,
        output_dir: Path,
        no_input: bool = True,
    ) -> Path:
        from cookiecutter.main import cookiecutter  # lazy import

        res_dir = cookiecutter(
            str(template_dir),
            no_input=no_input,
            extra_context=extra_context,
            output_dir=str(output_dir),
        )
        return Path(res_dir)
