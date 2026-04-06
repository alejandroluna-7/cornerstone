"""KedroSession outbound adapter — implements IPipelineRunner via KedroSession."""
import uuid
from pathlib import Path

from kedro.framework.session import KedroSession
from kedro.framework.startup import bootstrap_project

from {{cookiecutter.package_name}}.ports.interfaces import IPipelineRunner


class KedroSessionRunner(IPipelineRunner):
    """Wraps KedroSession to implement IPipelineRunner."""

    def __init__(self, project_path: Path | None = None) -> None:
        self._project_path = project_path or Path.cwd()
        bootstrap_project(self._project_path)

    def list_pipelines(self) -> dict[str, object]:
        with KedroSession.create(project_path=self._project_path) as session:
            ctx = session.load_context()
            return {
                name: {"node_count": len(pipe.nodes)}
                for name, pipe in ctx.pipelines.items()
            }

    def describe_pipeline(self, name: str) -> dict[str, object]:
        with KedroSession.create(project_path=self._project_path) as session:
            ctx = session.load_context()
            if name not in ctx.pipelines:
                return {"error": f"Pipeline '{name}' not found", "available": list(ctx.pipelines)}
            pipe = ctx.pipelines[name]
            return {
                "name": name,
                "nodes": [n.name for n in pipe.nodes],
                "inputs": sorted(pipe.inputs()),
                "outputs": sorted(pipe.outputs()),
                "all_inputs": sorted(pipe.all_inputs()),
            }

    def run_pipeline(self, name: str, params: dict[str, object]) -> dict[str, object]:
        run_id = str(uuid.uuid4())[:8]
        try:
            with KedroSession.create(project_path=self._project_path, extra_params=params) as session:
                session.run(pipeline_name=name)
            return {"run_id": run_id, "status": "ok", "error": None}
        except Exception as exc:
            return {"run_id": run_id, "status": "error", "error": str(exc)}

    def get_catalog_entry(self, dataset_name: str) -> dict[str, object]:
        with KedroSession.create(project_path=self._project_path) as session:
            ctx = session.load_context()
            if dataset_name not in ctx.catalog.list():
                return {"error": f"Dataset '{dataset_name}' not found", "available": ctx.catalog.list()}
            dataset = ctx.catalog._get_dataset(dataset_name)  # noqa: SLF001
            return {
                "name": dataset_name,
                "type": type(dataset).__name__,
                "config": getattr(dataset, "_describe", lambda: {})(),
            }

    def visualize_dag(self, name: str) -> dict[str, object]:
        with KedroSession.create(project_path=self._project_path) as session:
            ctx = session.load_context()
            if name not in ctx.pipelines:
                return {"error": f"Pipeline '{name}' not found"}
            pipe = ctx.pipelines[name]
            lines = ["graph LR"]
            for n in pipe.nodes:
                for inp in n.inputs:
                    if not inp.startswith("params:"):
                        lines.append(f'    {inp.replace("-", "_")} --> {n.name.replace("-", "_")}')
                for out in n.outputs:
                    lines.append(f'    {n.name.replace("-", "_")} --> {out.replace("-", "_")}')
            return {"pipeline": name, "mermaid": "\n".join(lines)}
