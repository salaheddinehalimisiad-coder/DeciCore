"""Accessibilité au clavier et aux lecteurs d'écran (ENF-07).

``apply`` parcourt la fenêtre une fois construite :
- chaque bouton, case à cocher et bouton radio d'un écran reçoit une lettre soulignée unique
  dans cet écran (Alt + lettre), sans reprendre celles des menus ;
- chaque contrôle reçoit un nom accessible (son libellé, ou celui de sa ligne de formulaire) ;
- chaque bouton sans infobulle reçoit son libellé en infobulle.
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractButton,
    QFormLayout,
    QLabel,
    QMainWindow,
    QWidget,
)

from mcda_app.views.common import Page

# lettres des menus (Fichier, éDition, aNalyse, aFfichage, Aide) : Alt + lettre les ouvre déjà
RESERVED = frozenset("fdnaé")


def plain(text: str) -> str:
    """Libellé sans marque de raccourci (« &Ouvrir » → « Ouvrir »)."""
    return text.replace("&&", "\0").replace("&", "").replace("\0", "&")


def add_mnemonic(text: str, used: set[str]) -> str:
    """Insère « & » devant la première lettre libre ; renvoie le texte inchangé sinon."""
    if not text or "&" in text or "\n" in text:
        return text
    for index, char in enumerate(text):
        key = char.casefold()
        if char.isalpha() and key not in used and key not in RESERVED:
            used.add(key)
            return text[:index] + "&" + text[index:]
    return text


def _buttons(page: QWidget) -> list[QAbstractButton]:
    return [b for b in page.findChildren(QAbstractButton) if b.text()]


def apply(window: QMainWindow) -> None:
    for page in window.findChildren(Page):
        used = {
            b.text()[b.text().index("&") + 1].casefold()
            for b in _buttons(page)
            if "&" in b.text()[:-1]
        }
        for button in _buttons(page):
            button.setText(add_mnemonic(button.text(), used))
    for button in window.findChildren(QAbstractButton):
        label = plain(button.text()).strip()
        if label and not button.accessibleName():
            button.setAccessibleName(label)
        if label and not button.toolTip():
            button.setToolTip(label)
    for form in window.findChildren(QFormLayout):
        for row in range(form.rowCount()):
            label_item = form.itemAt(row, QFormLayout.ItemRole.LabelRole)
            field_item = form.itemAt(row, QFormLayout.ItemRole.FieldRole)
            if label_item is None or field_item is None:
                continue
            label_widget, field = label_item.widget(), field_item.widget()
            if isinstance(label_widget, QLabel) and field is not None:
                label_widget.setBuddy(field)  # clic ou Alt+lettre du libellé : focus sur le champ
                if not field.accessibleName():
                    field.setAccessibleName(plain(label_widget.text()))
