"""Kedro lifecycle hooks — observability and monitoring."""
import logging

from kedro.framework.hooks import hook_impl
from kedro.pipeline.node import Node

logger = logging.getLogger(__name__)


class PipelineHooks:
    """Logs node start/end/error for observability. Replace with OTel if needed."""

    @hook_impl
    def before_node_run(
        self,
        node: Node,
        catalog: object,
        inputs: dict,
        is_async: bool,
        session_id: str,
    ) -> None:
        logger.info("node_start", extra={"node": node.name, "session": session_id})

    @hook_impl
    def after_node_run(
        self,
        node: Node,
        catalog: object,
        inputs: dict,
        outputs: dict,
        is_async: bool,
        session_id: str,
    ) -> None:
        logger.info(
            "node_complete",
            extra={"node": node.name, "session": session_id, "outputs": list(outputs)},
        )

    @hook_impl
    def on_node_error(
        self,
        error: Exception,
        node: Node,
        catalog: object,
        inputs: dict,
        is_async: bool,
        session_id: str,
    ) -> None:
        logger.error(
            "node_error",
            extra={"node": node.name, "session": session_id, "error": str(error)},
        )
