"""Collect all BDD scenarios from features directory."""

from pytest_bdd import scenarios

scenarios("../features/graph_queries.feature")
scenarios("../features/graph_population.feature")
scenarios("../features/graph_query_tool.feature")
