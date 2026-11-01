"""Ouvre la vraie fenêtre DeciCore par le point d'entrée réel, relève sa géométrie, la ferme.

Une sécurité ferme tout au bout de 15 s, même en cas d'erreur, pour ne jamais bloquer le script.
"""

import sys
import traceback

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from mcda_app import main as entry

state: dict = {"window": None}  # fenêtre trouvée, partagée entre les minuteurs


def report() -> None:
    try:
        app = QApplication.instance()
        visible = [w for w in app.topLevelWidgets() if w.isVisible() and w.windowTitle()]
        window = state["window"] = visible[0]
        screen = window.screen()
        print("fenetre trouvee     :", window.windowTitle())
        print("ecran (zone utile)  :", screen.availableGeometry())
        print("ecran (complet)     :", screen.geometry(), "echelle", screen.devicePixelRatio())
        print("fenetre (cadre)     :", window.frameGeometry())
        print("taille minimale     :", window.minimumSizeHint(), window.minimumSize())
        print("maximisee           :", window.isMaximized(), "| etat", window.windowState())
        window.toggle_full_screen()
        QTimer.singleShot(800, after_fullscreen)
    except Exception:  # noqa: BLE001 - diagnostic : tout afficher
        traceback.print_exc()
        close()


def after_fullscreen() -> None:
    window = state["window"]
    try:
        print("F11 -> plein ecran  :", window.isFullScreen(), window.geometry())
    finally:
        close()


def close() -> None:
    window = state["window"]
    if window is not None:
        window.controller.dirty = False  # pas de question « enregistrer ? »
    QApplication.instance().quit()


application = QApplication(sys.argv)
entry.QApplication = lambda _argv: application  # main() réutilise cette application
QTimer.singleShot(2000, report)
QTimer.singleShot(15000, lambda: (print("SECURITE : arret apres 15 s"), close()))
sys.exit(entry.main())
