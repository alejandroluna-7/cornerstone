"""
MCP inbound adapter — thin @mcp.tool() wrappers around GraphService.
create_mcp_app(service) is the only public API; used by server.py and test fixtures.
"""

from fastmcp import FastMCP

from graph_service.domain.service import GraphService


def create_mcp_app(service: GraphService) -> FastMCP:
    mcp = FastMCP("Graph Service")

    @mcp.tool()
    def get_callers(db_name: str, sp_name: str) -> dict:
        """Return all SPs that call the given SP. Use to understand upstream impact."""
        return service.get_callers(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def get_callees(db_name: str, sp_name: str) -> dict:
        """Return all SPs called by the given SP. Use to map downstream dependencies."""
        return service.get_callees(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def get_reads(db_name: str, sp_name: str) -> dict:
        """Return all tables the given SP reads (SELECT, JOIN). Use for data lineage."""
        return service.get_reads(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def get_writes(db_name: str, sp_name: str) -> dict:
        """Return all tables the given SP writes to (INSERT, UPDATE, DELETE, MERGE)."""
        return service.get_writes(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def get_side_effects(db_name: str, sp_name: str) -> dict:
        """
        Classify SP side effects for the characterization-tester.

        Returns TESTABLE if all writes are to internal tables reversible via ROLLBACK.
        Returns UNTESTABLE if the SP writes to external systems (email, SAP, linked servers).
        """
        return service.get_side_effects(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def get_entry_points(db_name: str) -> dict:
        """
        Return all SPs with no callers — entry points to business logic.
        Use as starting points for bottom-up analysis.
        """
        return service.get_entry_points(db_name=db_name)

    @mcp.tool()
    def get_cross_server_refs(db_name: str, sp_name: str) -> dict:
        """Return all linked server references made by the given SP."""
        return service.get_cross_server_refs(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def get_schedule(db_name: str, sp_name: str) -> dict:
        """Return SQL Server Agent Job schedules for the given SP."""
        return service.get_schedule(db_name=db_name, sp_name=sp_name)

    @mcp.tool()
    def list_databases(query: str = "") -> dict:
        """List all databases available in the graph store. Optionally filter by name fragment."""
        return service.list_databases(query=query)

    @mcp.tool()
    def build_graph(db_name: str, source_path: str) -> dict:
        """Build a dependency graph from SQL source files and persist it to the store."""
        return service.build_graph(db_name=db_name, source_path=source_path)

    @mcp.tool()
    def rebuild_graph(db_name: str, source_path: str) -> dict:
        """Rebuild an existing graph after source changes, replacing the previous version."""
        return service.rebuild_graph(db_name=db_name, source_path=source_path)

    @mcp.tool()
    def get_build_status(db_name: str) -> dict:
        """Return the build status of the graph for a given database."""
        return service.get_build_status(db_name=db_name)

    @mcp.tool()
    def query_graph(db_name: str, sql: str) -> dict:
        """
        Run an ad-hoc SQL query over the dependency graph for the given database.

        The graph is projected into two tables:
          nodes(id)
          edges(from_node, to_node, type, operation, schema, detail)

        Only SELECT and WITH queries are accepted. Mutations (INSERT, UPDATE, DELETE,
        DROP) are rejected by both input validation and SQLite PRAGMA query_only.

        Returns: {db_name, sql, rows: [...], row_count: N}
        """
        return service.query_graph(db_name=db_name, sql=sql)

    return mcp
