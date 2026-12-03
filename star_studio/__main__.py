from __future__ import annotations

import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError:
        print("star-studio: PySide6 is required; install with python -m pip install -e .[studio]")
        return 1
    from star_studio.application import StarStudioApplication

    app = StarStudioApplication.instance() or StarStudioApplication(argv)
    project = Path(argv[0]).resolve() if argv and not argv[0].startswith("-") else None
    window = app.create_window(project)
    window.show()
    return app.exec()
