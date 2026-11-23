"""Libellés externalisés de l'interface (ENF-07) : français (source) et arabe, de droite à gauche.

Le français écrit dans le code sert de clé (principe de gettext) ; chaque langue est un fichier
JSON « texte français → traduction » placé à côté de ce module (``ar.json``). Ajouter une langue
revient à ajouter un fichier et une entrée dans ``LANGUAGES``, sans toucher aux écrans.

``apply`` traduit la fenêtre déjà construite : menus, actions, boutons, libellés, titres de
section, explorateur et onglets. Le texte d'origine est mémorisé sur chaque élément, ce qui
permet de revenir au français et de détecter un texte recalculé par l'écran entre-temps. Les
contenus calculés (noms des alternatives, nombres, rapport) restent tels quels.
"""

from __future__ import annotations

import json
from functools import cache
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import (
    QAbstractButton,
    QApplication,
    QGroupBox,
    QLabel,
    QLineEdit,
    QTabWidget,
    QTreeWidget,
    QTreeWidgetItemIterator,
    QWidget,
)

FOLDER = Path(__file__).resolve().parent
LANGUAGES = {"fr": "Français", "ar": "العربية"}
RIGHT_TO_LEFT = frozenset({"ar"})
_state = {"language": "fr"}


@cache
def catalog(language: str) -> dict[str, str]:
    """Traductions d'une langue ; clés comparées sans « & » ni casse."""
    path = FOLDER / f"{language}.json"
    if language == "fr" or not path.exists():
        return {}
    raw: dict[str, str] = json.loads(path.read_text(encoding="utf-8"))
    return {_key(k): v for k, v in raw.items() if not k.startswith("_")}


def _key(text: str) -> str:
    return text.replace("&", "").strip().casefold()


def current() -> str:
    return _state["language"]


def set_language(language: str) -> None:
    if language not in LANGUAGES:
        raise ValueError(f"Langue inconnue : {language}")
    _state["language"] = language
    app = QApplication.instance()
    if isinstance(app, QApplication):
        direction = (Qt.LayoutDirection.RightToLeft if language in RIGHT_TO_LEFT
                     else Qt.LayoutDirection.LeftToRight)  # fmt: skip
        app.setLayoutDirection(direction)


def tr(text: str, language: str | None = None) -> str:
    """Traduction d'un libellé ; le texte d'origine s'il n'est pas au catalogue."""
    lang = language or current()
    if lang == "fr" or not text:
        return text
    table = catalog(lang)
    found = table.get(_key(text))
    if found is not None:
        return found
    # infobulle d'action « Ouvrir (Ctrl+O) » : on traduit le libellé, le raccourci reste
    head, sep, tail = text.rpartition(" (")
    if sep and tail.endswith(")") and _key(head) in table:
        return f"{table[_key(head)]} ({tail}"
    return text


def _translated(obj: object, value: str, prop: str = "") -> str:
    """Texte à afficher pour ``obj`` : retrouve la source française même après traduction."""
    source_prop, shown_prop = f"i18n_src{prop}", f"i18n_out{prop}"
    get = getattr(obj, "property")  # noqa: B009 — QObject
    source, shown = get(source_prop), get(shown_prop)
    if source is None or value != shown:  # première fois, ou texte recalculé par l'écran
        source = value
    out = tr(str(source))
    obj.setProperty(source_prop, source)  # type: ignore[attr-defined]
    obj.setProperty(shown_prop, out)  # type: ignore[attr-defined]
    return out


def apply(root: QWidget) -> None:
    """Traduit tous les libellés statiques de ``root`` dans la langue courante."""
    _actions_and_buttons(root)
    _labels_and_fields(root)
    _tabs_and_trees(root)


def _actions_and_buttons(root: QWidget) -> None:
    for action in root.findChildren(QAction):
        if action.text():
            action.setText(_translated(action, action.text()))
        if action.toolTip():
            action.setToolTip(_translated(action, action.toolTip(), "_tip"))
    for button in root.findChildren(QAbstractButton):
        if button.text():
            button.setText(_translated(button, button.text()))
        if button.toolTip():
            button.setToolTip(_translated(button, button.toolTip(), "_tip"))


def _labels_and_fields(root: QWidget) -> None:
    for label in root.findChildren(QLabel):
        text = label.text()
        if text and "<" not in text:  # le texte riche est calculé : il reste tel quel
            label.setText(_translated(label, text))
    for box in root.findChildren(QGroupBox):
        box.setTitle(_translated(box, box.title()))
    for edit in root.findChildren(QLineEdit):
        if edit.placeholderText():
            edit.setPlaceholderText(_translated(edit, edit.placeholderText(), "_ph"))


def _tabs_and_trees(root: QWidget) -> None:
    for tabs in root.findChildren(QTabWidget):
        for index in range(tabs.count()):
            tabs.setTabText(index, _translated(tabs, tabs.tabText(index), f"_tab{index}"))
    for tree in root.findChildren(QTreeWidget):
        iterator = QTreeWidgetItemIterator(tree)
        index = 0
        while iterator.value():
            item = iterator.value()
            item.setText(0, _translated(tree, item.text(0), f"_item{index}"))
            iterator += 1
            index += 1
