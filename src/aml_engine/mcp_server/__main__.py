"""Module entrypoint for `python -m aml_engine.mcp_server`."""

from __future__ import annotations

if __name__ == "__main__" and __package__ in {None, ""}:
    import pathlib
    import sys

    src_root = pathlib.Path(__file__).resolve().parents[2]
    if str(src_root) not in sys.path:
        sys.path.insert(0, str(src_root))
    from aml_engine.mcp_server.server import main
else:
    from .server import main

if __name__ == "__main__":
    raise SystemExit(main())
