"""
SubprocessGraphBuilder — outbound adapter implementing GraphBuilderPort.
Runs graph_builder CLI as a subprocess and parses JSON output.
"""

import json
import subprocess


class SubprocessGraphBuilder:
    def build(self, source_path: str) -> dict:
        try:
            result = subprocess.run(
                ["python", "-m", "graph_builder.main", source_path],
                capture_output=True,
                text=True,
                check=True,
            )
            return json.loads(result.stdout)
        except FileNotFoundError as exc:
            raise FileNotFoundError(
                f"graph_builder not found. "
                f"Install graph_builder before running build operations. ({exc})"
            ) from exc
        except subprocess.CalledProcessError as exc:
            raise RuntimeError(
                f"graph_builder failed (exit {exc.returncode}): {exc.stderr}"
            ) from exc
