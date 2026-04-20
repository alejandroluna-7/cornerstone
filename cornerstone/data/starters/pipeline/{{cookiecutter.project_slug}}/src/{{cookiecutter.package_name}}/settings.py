"""Kedro settings — hooks and plugin configuration."""
from {{cookiecutter.package_name}}.hooks import PipelineHooks

HOOKS = (PipelineHooks(),)

# Uncomment to enable parallel runner by default:
# from kedro.runner import ParallelRunner
# RUNNER = "ParallelRunner"
