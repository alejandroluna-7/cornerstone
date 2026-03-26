#!/usr/bin/env python3
"""
generate_stubs.py — Spec-driven stub generator for cornerstone-builder.

Reads ``.feature`` files and generates Hexagonal Architecture stubs
(domain, ports, adapters, and step definitions) to bootstrap a project,
enforcing targeting per ADR-0011 and ADR-0013.

Design philosophy
-----------------
The generator follows a *spec-first* workflow: you write a Gherkin
feature file describing the desired behaviour, then run this tool to
scaffold the matching implementation skeleton.  This enforces the
discipline of thinking about the *what* before the *how*, and guarantees
that every bounded context has the same four-layer structure from day one.

Hexagonal Architecture layout produced
--------------------------------------
For each ``*.feature`` file whose stem is ``<name>``, the following
files are created under *src_dir* (skipping files that already exist,
so the generator is safe to re-run after partial implementation):

.. code-block:: text

    <src_dir>/
      domain/
        <name>_service.py      ← pure business logic, no I/O
      ports/
        <name>_port.py         ← typing.Protocol interface
      adapters/
        inbound/
          mcp_<name>.py        ← FastMCP tool / FastAPI route
        outbound/
          store_<name>.py      ← concrete persistence adapter

Why ``typing.Protocol`` for ports?
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
``Protocol`` allows structural sub-typing: any class that implements the
required methods satisfies the port contract without inheriting from a
base class.  This decouples adapters from the domain completely, making
it trivial to swap implementations (e.g., in-memory stub in tests, real
DB adapter in production) without touching domain code.
"""

import sys
from pathlib import Path


def main() -> None:
    """
    Entry point: parse CLI arguments and drive stub generation.

    Algorithm
    ~~~~~~~~~
    1. Validate that *features_dir* exists; abort with exit code 1 if not.
    2. Create the four architecture directories under *src_dir* (and their
       ``__init__.py`` files) if they do not already exist.
    3. Walk every ``*.feature`` file recursively under *features_dir*.
       For each file:

       a. Derive ``feature_name`` from the file stem.
       b. Write a domain service stub (``domain/<name>_service.py``).
       c. Write a port Protocol stub (``ports/<name>_port.py``).
       d. Write an inbound adapter stub (``adapters/inbound/mcp_<name>.py``).
       e. Write an outbound adapter stub (``adapters/outbound/store_<name>.py``).

       All writes are guarded by an existence check, so re-running the
       generator on a partially implemented bounded context is safe.
    4. Print a summary line and exit 0.

    Why exit codes?
    ~~~~~~~~~~~~~~~
    This script is called from CI.  Returning explicit exit codes lets
    pipeline steps distinguish "no features found" (exit 1, config error)
    from "generation succeeded" (exit 0), and the shell can propagate
    failures correctly without parsing stdout.

    Usage
    -----
    .. code-block:: bash

        python tools/generate_stubs.py features/ src/

    Arguments (positional, via ``sys.argv``)
    ----------------------------------------
    features_dir:
        Path to the directory tree containing ``.feature`` files.
    src_dir:
        Path to the Python source root where the architecture skeleton
        will be created.
    """
    if len(sys.argv) < 3:
        print("Usage: python tools/generate_stubs.py <features_dir> <src_dir>")
        sys.exit(2)

    features_dir = Path(sys.argv[1])
    src_dir = Path(sys.argv[2])

    if not features_dir.exists():
        print(f"ERROR: {features_dir} does not exist.", file=sys.stderr)
        sys.exit(1)

    domain_dir = src_dir / "domain"
    ports_dir = src_dir / "ports"
    adapters_inbound_dir = src_dir / "adapters" / "inbound"
    adapters_outbound_dir = src_dir / "adapters" / "outbound"

    # Create the directory skeleton upfront so every feature gets a
    # consistent home regardless of discovery order.
    directories = [domain_dir, ports_dir, adapters_inbound_dir, adapters_outbound_dir]
    for d in directories:
        d.mkdir(parents=True, exist_ok=True)
        init_file = d / "__init__.py"
        if not init_file.exists():
            init_file.touch()
            print(f"Created: {init_file.relative_to(src_dir.parent)}")

    # Generate stubs for each feature file discovered under features_dir.
    count = 0
    for feature_file in features_dir.rglob("*.feature"):
        feature_name = feature_file.stem

        # ── Domain stub ───────────────────────────────────────────────────
        # The domain layer contains pure Python logic: no I/O, no framework
        # imports.  The NotImplementedError is intentional — it forces
        # developers to implement the real logic before tests can pass.
        domain_file = domain_dir / f"{feature_name}_service.py"
        if not domain_file.exists():
            domain_file.write_text(
                f'"""Domain logic for {feature_name}"""\n\n'
                f"def process_{feature_name}():\n"
                f'    """\n'
                f"    Generated from: {feature_file.name}\n"
                f'    """\n'
                f"    raise NotImplementedError\n"
            )

        # ── Port stub ─────────────────────────────────────────────────────
        # A Protocol class defines the contract that inbound and outbound
        # adapters must satisfy.  Using ``Protocol`` (PEP 544) avoids
        # coupling adapters to a concrete base class.
        port_file = ports_dir / f"{feature_name}_port.py"
        if not port_file.exists():
            interface_name = (
                "I"
                + feature_name.replace("_", " ").title().replace(" ", "")
                + "Port"
            )
            port_file.write_text(
                f'"""Ports for {feature_name}"""\n'
                f"from typing import Protocol\n\n"
                f"class {interface_name}(Protocol):\n"
                f"    def execute(self) -> None:\n"
                f"        ...\n"
            )

        # ── Inbound adapter stub (MCP/API) ────────────────────────────────
        # Inbound adapters translate external triggers (HTTP requests, MCP
        # tool calls, CLI invocations) into domain calls.
        adapter_in_file = adapters_inbound_dir / f"mcp_{feature_name}.py"
        if not adapter_in_file.exists():
            adapter_in_file.write_text(
                f'"""Inbound adapter for {feature_name}"""\n\n'
                f"# TODO: Implement FastMCP tool or FastAPI route mapped to domain\n"
            )

        # ── Outbound adapter stub (DB/Store) ──────────────────────────────
        # Outbound adapters implement the port Protocol and translate domain
        # calls into external side-effects (database writes, HTTP calls, etc.)
        interface_name = (
            "I"
            + feature_name.replace("_", " ").title().replace(" ", "")
            + "Port"
        )
        adapter_out_file = adapters_outbound_dir / f"store_{feature_name}.py"
        if not adapter_out_file.exists():
            adapter_out_file.write_text(
                f'"""Outbound adapter for {feature_name}"""\n\n'
                f"# TODO: Implement concrete ports matching {interface_name}\n"
            )

        count += 1

    print(f"OK — Stubs generation completed for {count} features in {src_dir}")
    sys.exit(0)


if __name__ == "__main__":
    main()
