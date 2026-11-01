"""Point d'entrée de l'application graphique DeciCore (PySide6)."""

import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from mcda_app import theme
from mcda_app.controllers.project import ProjectController
from mcda_app.main_window import MainWindow

RESOURCES = Path(__file__).parent / "resources"


def main() -> int:
    app = QApplication(sys.argv)
    app.setApplicationName("DeciCore")
    app.setWindowIcon(QIcon(str(RESOURCES / "logo_decicore.ico")))
    app.setStyleSheet(theme.STYLESHEET)
    controller = ProjectController(Path.home() / "decicore.db")
    window = MainWindow(controller)
    window.showMaximized()  # occupe tout l'écran, quelle que soit sa taille
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
