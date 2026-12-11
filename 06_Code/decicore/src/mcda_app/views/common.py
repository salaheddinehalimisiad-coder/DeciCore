"""Shared UI primitives and reusable components for DeciCore."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from mcda_app import theme

BADGE_TONES: dict[str, tuple[str, str, str]] = {
    "ok": (theme.OK_BG, theme.OK, "#A7F3D0"),
    "warning": (theme.WARNING_BG, theme.WARNING, "#FDE68A"),
    "error": (theme.ERROR_BG, theme.ERROR, "#FECACA"),
    "info": (theme.INFO_BG, theme.INFO, "#BFDBFE"),
    "neutral": (theme.SUBTLE, theme.MUTED, theme.BORDER),
}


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
    table.setAlternatingRowColors(True)
    table.verticalHeader().setDefaultSectionSize(30)
    return table


def item_at(table: QTableWidget, row: int, column: int) -> QTableWidgetItem:
    """Cellule existante (Qt renvoie None pour une case jamais remplie)."""
    item = table.item(row, column)
    if item is None:
        raise LookupError(f"Cellule ({row}, {column}) vide")
    return item


def status_badge(text: str, tone: str = "neutral") -> QLabel:
    """Compact semantic pill badge."""
    bg, fg, border = BADGE_TONES.get(tone, BADGE_TONES["neutral"])
    label = QLabel(text)
    label.setStyleSheet(
        f"background: {bg}; color: {fg}; border: 1px solid {border}; "
        "border-radius: 4px; padding: 2px 8px; font-size: 8.5pt; font-weight: 600;"
    )
    return label


def style_badge(label: QLabel, text: str, tone: str = "neutral") -> None:
    """Update an existing QLabel badge in place."""
    bg, fg, border = BADGE_TONES.get(tone, BADGE_TONES["neutral"])
    label.setText(text)
    label.setStyleSheet(
        f"background: {bg}; color: {fg}; border: 1px solid {border}; "
        "border-radius: 4px; padding: 2px 8px; font-size: 8.5pt; font-weight: 600;"
    )


def page_header(title: str, subtitle: str, *actions: QWidget) -> QWidget:
    """Compact page header with title, muted subtitle, right actions, and subtle divider."""
    container = QWidget()
    outer = QVBoxLayout(container)
    outer.setContentsMargins(0, 0, 0, 4)
    outer.setSpacing(10)

    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    texts = QVBoxLayout()
    texts.setSpacing(2)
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
    outer.addLayout(row)

    divider = QFrame()
    divider.setObjectName("pageDivider")
    divider.setFrameShape(QFrame.Shape.HLine)
    outer.addWidget(divider)
    return container


def section_title(text: str) -> QLabel:
    label = QLabel(text.upper())
    label.setObjectName("sectionTitle")
    return label


class SummaryStrip(QFrame):
    """Compact horizontal key-value summary bar without decorative card bloat."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("summaryStrip")
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(14, 8, 14, 8)
        self._layout.setSpacing(20)
        self._items: list[tuple[QLabel, QLabel]] = []

    def set_metrics(self, metrics: list[tuple[str, str, str]]) -> None:
        """Set metrics as (label, value, color_hex)."""
        while self._layout.count():
            child = self._layout.takeAt(0)
            if child is not None:
                widget = child.widget()
                if widget is not None:
                    widget.deleteLater()
        self._items.clear()
        for idx, (caption, value, color) in enumerate(metrics):
            if idx > 0:
                sep = QFrame()
                sep.setFrameShape(QFrame.Shape.VLine)
                sep.setStyleSheet(f"color: {theme.BORDER};")
                self._layout.addWidget(sep)
            box = QWidget()
            col = QVBoxLayout(box)
            col.setContentsMargins(0, 0, 0, 0)
            col.setSpacing(1)
            cap = QLabel(caption.upper())
            cap.setObjectName("sectionTitle")
            val = QLabel(value)
            val.setStyleSheet(f"font-size: 10.5pt; font-weight: 600; color: {color};")
            col.addWidget(cap)
            col.addWidget(val)
            self._layout.addWidget(box)
            self._items.append((cap, val))
        self._layout.addStretch(1)


class CollapsibleSection(QWidget):
    """Expandable/collapsible section (collapsed by default for advanced details)."""

    def __init__(self, title: str, content: QWidget, expanded: bool = False) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 2, 0, 0)
        layout.setSpacing(6)
        self.toggle = QToolButton()
        self.toggle.setObjectName("collapseToggle")
        self.toggle.setCheckable(True)
        self.toggle.setChecked(expanded)
        self._title = title
        self._content = content
        self._sync(expanded)
        self.toggle.toggled.connect(self._sync)
        layout.addWidget(self.toggle)
        layout.addWidget(content)

    def _sync(self, expanded: bool) -> None:
        arrow = "▾" if expanded else "▸"
        self.toggle.setText(f"{arrow}  {self._title.upper()}")
        self._content.setVisible(expanded)


class Page(QWidget):
    """Écran du document central : marges et espacement professionnels."""

    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("center")
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(24, 18, 24, 18)
        self.layout_.setSpacing(14)
