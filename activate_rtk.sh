#!/usr/bin/env bash
# rtk-cornerstone-managed
# Source this file to activate RTK token compression for this shell session.
export PATH="/home/elcubonegro/homebrew/bin:$PATH"
for _cmd in git pytest ls ruff; do
  alias "$_cmd"="rtk run -- $_cmd"
done
echo "[rtk] Token compression active (project scope)"
