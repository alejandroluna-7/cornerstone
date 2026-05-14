"""
GraphService — domain layer.
Pure Python, zero framework imports.
All edge keys use "from"/"to" (test fixture convention).
"""

import datetime
import sqlite3
from typing import Any

# External system keywords that flag an SP as having non-reversible side effects
EXTERNAL_KEYWORDS = {
    "email_queue",
    "smtp",
    "sap",
    "sap_integration",
    "linked_server",
    "openquery",
    "external",
    "integration",
    "notification",
}

_WRITE_TYPES = {"WRITES", "DELETE", "MERGE"}


class GraphService:
    def __init__(self, store: Any, builder: Any) -> None:
        self._store = store
        self._builder = builder

    # ── helpers ───────────────────────────────────────────────────────────────

    def _is_external(self, target: str) -> bool:
        t = target.lower()
        return any(kw in t for kw in EXTERNAL_KEYWORDS)

    def _edges_from(self, graph: dict, sp_name: str, edge_type: str) -> list[dict]:
        return [
            e
            for e in graph.get("edges", [])
            if e.get("from", "").lower() == sp_name.lower()
            and e.get("type", "").upper() == edge_type.upper()
        ]

    def _edges_to(self, graph: dict, sp_name: str, edge_type: str) -> list[dict]:
        return [
            e
            for e in graph.get("edges", [])
            if e.get("to", "").lower() == sp_name.lower()
            and e.get("type", "").upper() == edge_type.upper()
        ]

    # ── query tools ───────────────────────────────────────────────────────────

    def get_callers(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        callers = [e["from"] for e in self._edges_to(graph, sp_name, "CALLS")]
        return {"sp_name": sp_name, "callers": callers, "count": len(callers)}

    def get_callees(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        callees = [e["to"] for e in self._edges_from(graph, sp_name, "CALLS")]
        return {"sp_name": sp_name, "callees": callees, "count": len(callees)}

    def get_reads(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        tables = [
            {"table": e["to"], "schema": e.get("schema", "")}
            for e in self._edges_from(graph, sp_name, "READS")
        ]
        return {"sp_name": sp_name, "reads": tables, "count": len(tables)}

    def get_writes(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        tables = [
            {"table": e["to"], "operation": e.get("operation", e.get("type", "WRITES"))}
            for e in graph.get("edges", [])
            if e.get("from", "").lower() == sp_name.lower()
            and e.get("type", "").upper() in _WRITE_TYPES
        ]
        return {"sp_name": sp_name, "writes": tables, "count": len(tables)}

    def get_side_effects(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        write_edges = [
            e
            for e in graph.get("edges", [])
            if e.get("from", "").lower() == sp_name.lower()
            and e.get("type", "").upper() in _WRITE_TYPES
        ]
        linked_edges = self._edges_from(graph, sp_name, "USES_LINKED_SERVER")

        external_writes = [e for e in write_edges if self._is_external(e.get("to", ""))]
        safe_writes = [e for e in write_edges if not self._is_external(e.get("to", ""))]
        linked_servers = [e["to"] for e in linked_edges]

        testable = len(external_writes) == 0 and len(linked_servers) == 0
        return {
            "sp_name": sp_name,
            "classification": "TESTABLE" if testable else "UNTESTABLE",
            "safe_writes": [e["to"] for e in safe_writes],
            "external_writes": [e["to"] for e in external_writes],
            "linked_servers": linked_servers,
            "recommendation": (
                "Safe to test with BEGIN TRAN / ROLLBACK"
                if testable
                else (
                    f"UNTESTABLE — non-reversible side effects detected: "
                    f"external_writes={[e['to'] for e in external_writes]}, "
                    f"linked_servers={linked_servers}"
                )
            ),
        }

    def get_entry_points(self, db_name: str) -> dict:
        graph = self._store.load(db_name)
        all_nodes = {n["id"] for n in graph.get("nodes", []) if "id" in n}
        called = {e["to"] for e in graph.get("edges", []) if e.get("type", "").upper() == "CALLS"}
        entry_points = sorted(all_nodes - called)
        return {"db_name": db_name, "entry_points": entry_points, "count": len(entry_points)}

    def get_cross_server_refs(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        refs = [
            {"linked_server": e["to"], "detail": e.get("detail", "")}
            for e in self._edges_from(graph, sp_name, "USES_LINKED_SERVER")
        ]
        return {"sp_name": sp_name, "cross_server_refs": refs, "count": len(refs)}

    def get_schedule(self, db_name: str, sp_name: str) -> dict:
        graph = self._store.load(db_name)
        schedules = [
            {
                "job_name": e["from"],
                "schedule": e.get("schedule", "unknown"),
                "enabled": e.get("enabled", True),
            }
            for e in self._edges_to(graph, sp_name, "RUNS_ON_SCHEDULE")
        ]
        return {"sp_name": sp_name, "schedules": schedules, "count": len(schedules)}

    def list_databases(self, query: str = "") -> dict:
        dbs = self._store.list_databases(query)
        return {"databases": dbs, "count": len(dbs)}

    # ── population tools ──────────────────────────────────────────────────────

    def build_graph(self, db_name: str, source_path: str) -> dict:
        graph = self._builder.build(source_path)
        meta = {
            "built_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "node_count": len(graph.get("nodes", [])),
            "edge_count": len(graph.get("edges", [])),
            "source_path": source_path,
        }
        self._store.save(db_name, graph, meta)
        return {"status": "built", "db_name": db_name, "node_count": meta["node_count"]}

    def rebuild_graph(self, db_name: str, source_path: str) -> dict:
        graph = self._builder.build(source_path)
        meta = {
            "built_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "node_count": len(graph.get("nodes", [])),
            "edge_count": len(graph.get("edges", [])),
            "source_path": source_path,
        }
        self._store.save(db_name, graph, meta)
        return {"status": "rebuilt", "db_name": db_name, "node_count": meta["node_count"]}

    def get_build_status(self, db_name: str) -> dict:
        if not self._store.exists(db_name):
            return {"status": "not_built", "db_name": db_name}
        meta = self._store.get_meta(db_name) or {}
        return {
            "status": "ready",
            "db_name": db_name,
            "built_at": meta.get("built_at"),
            "node_count": meta.get("node_count"),
            "source_path": meta.get("source_path"),
        }

    # ── ad-hoc query ──────────────────────────────────────────────────────────

    def query_graph(self, db_name: str, sql: str) -> dict:
        normalized = sql.strip().upper()
        if not (normalized.startswith("SELECT") or normalized.startswith("WITH")):
            raise ValueError(f"query_graph only accepts SELECT or WITH queries, got: {sql!r}")
        graph = self._store.load(db_name)
        conn = sqlite3.connect(":memory:")
        conn.row_factory = sqlite3.Row
        try:
            conn.execute("CREATE TABLE nodes (id TEXT)")
            conn.execute(
                "CREATE TABLE edges "
                "(from_node TEXT, to_node TEXT, type TEXT, "
                "operation TEXT, schema TEXT, detail TEXT)"
            )
            conn.executemany(
                "INSERT INTO nodes VALUES (?)",
                [(n.get("id", ""),) for n in graph.get("nodes", [])],
            )
            conn.executemany(
                "INSERT INTO edges VALUES (?,?,?,?,?,?)",
                [
                    (
                        e.get("from", ""),
                        e.get("to", ""),
                        e.get("type", ""),
                        e.get("operation", ""),
                        e.get("schema", ""),
                        e.get("detail", ""),
                    )
                    for e in graph.get("edges", [])
                ],
            )
            # Enforce read-only — mutations raise OperationalError after this point
            conn.execute("PRAGMA query_only = ON")
            rows = [dict(row) for row in conn.execute(sql)]
        finally:
            conn.close()
        return {"db_name": db_name, "sql": sql, "rows": rows, "row_count": len(rows)}
