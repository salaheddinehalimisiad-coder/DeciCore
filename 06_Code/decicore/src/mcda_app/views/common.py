"""Éléments d'interface partagés par les écrans."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mcda_app import theme


def cell(text: str, align: Qt.AlignmentFlag = Qt.AlignmentFlag.AlignCenter) -> QTableWidgetItem:
    """Cellule non modifiable d'un tableau de résultats."""
    item = QTableWidgetItem(text)
    item.setTextAlignment(align | Qt.AlignmentFlag.AlignVCenter)
    item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
    return item


def paint_rank(item: QTableWidgetItem, rank: int) -> None:
    """Colore une cellule selon le rang : plus foncé pour les premiers."""
    colors = theme.RANK_COLORS
    background, foreground = colors[rank - 1] if 1 <= rank <= len(colors) else theme.RANK_OTHER
    item.setBackground(QColor(background))
    item.setForeground(QColor(foreground))


def read_only_table() -> QTableWidget:
    table = QTableWidget()
    table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    table.verticalHeader().setDefaultSectionSize(30)
    return table


def item_at(table: QTableWidget, row: int, column: int) -> QTableWidgetItem:
    """Cellule existante (Qt renvoie None pour une case jamais remplie)."""
    item = table.item(row, column)
    if item is None:
        raise LookupError(f"Cellule ({row}, {column}) vide")
    return item


def page_header(title: str, subtitle: str, *actions: QWidget) -> QWidget:
    """Titre + sous-titre à gauche, boutons d'action à droite."""
    box = QWidget()
    row = QHBoxLayout(box)
    row.setContentsMargins(0, 0, 0, 0)
    texts = QVBoxLayout()
    h1 = QLabel(title)
    h1.setObjectName("h1")
    sub = QLabel(subtitle)
    sub.setObjectName("sub")
    sub.setWordWrap(True)
    texts.addWidget(h1)
    texts.addWidget(sub)
    row.addLayout(texts, 1)
    for action in actions:
        row.addWidget(action)
    return box


def section_title(text: str) -> QLabel:
    label = QLabel(text.upper())
    label.setObjectName("sectionTitle")
    return label


class Page(QWidget):
    """Écran du document central : marges et espacement des maquettes."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("center")
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(22, 18, 22, 18)
        self.layout_.setSpacing(14)
