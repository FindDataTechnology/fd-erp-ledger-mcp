#!/usr/bin/env python3
"""工具面自证——薄入口，判据在 `fd_open_data_protocol.surface_selfcheck`。"""

from __future__ import annotations

import sys
from pathlib import Path

from fd_open_data_protocol.surface_selfcheck import run_selfcheck

REPO = Path(__file__).resolve().parents[1]


def build_server():
    from fd_erp_ledger_mcp.server import create_server

    return create_server()


if __name__ == "__main__":
    sys.exit(run_selfcheck(manifest_path=REPO / "tool-surface.json", repo_root=REPO, build_server=build_server))
