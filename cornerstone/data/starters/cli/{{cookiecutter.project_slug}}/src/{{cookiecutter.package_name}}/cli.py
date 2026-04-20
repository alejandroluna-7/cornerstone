"""
CLI entry point for {{cookiecutter.project_name}}.
"""
import argparse
import sys

from {{cookiecutter.package_name}}.domain.service import DomainService
from {{cookiecutter.package_name}}.adapters.outbound.store import JsonFileStore
from {{cookiecutter.package_name}}.adapters.inbound.mcp import create_mcp_app

def _setup_service() -> DomainService:
    import os
    store_path = os.environ.get("STORE_PATH", "./store/data")
    store = JsonFileStore(store_path)
    return DomainService(store=store)

def main() -> int:
    parser = argparse.ArgumentParser(description="{{cookiecutter.description}}")
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Dual-mode architecture: expose the MCP server as a sub-command
    subparsers.add_parser("mcp", help="Start the MCP server")

    # Add an example command
    subparsers.add_parser("status", help="Check system status")

    args = parser.parse_args()

    if args.command == "mcp":
        service = _setup_service()
        app = create_mcp_app(service)
        app.run()
        return 0
    elif args.command == "status":
        service = _setup_service()
        print("System is operational. (Stub: implement actual status via service layer)")
        return 0
    else:
        parser.print_help()
        return 1

if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())  # pragma: no cover
