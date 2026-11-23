"""Carte de chaleur des rangs : alternatives (lignes) × méthodes (colonnes)."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from mcda_app import theme


def rank_color(rank: float, worst: float) -> QColor:
    """Du marine (1er) au blanc cassé (dernier), interpolé linéairement."""
    t = 0.0 if worst <= 1 else (rank - 1) / (worst - 1)
    start, end = QColor(theme.MARINE), QColor("#eef0f8")
    return QColor(
        int(start.red() + t * (end.red() - start.red())),
        int(start.green() + t * (end.green() - start.green())),
        int(start.blue() + t * (end.blue() - start.blue())),
    )


class RankHeatmap(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setMinimumHeight(200)
        self.rows: list[str] = []
        self.columns: list[str] = []
        self.ranks: np.ndarray = np.empty((0, 0))

    def show_ranks(self, rows: list[str], columns: list[str], ranks: np.ndarray | None) -> None:
        if ranks is None or ranks.size == 0:
            self.rows, self.columns, self.ranks = [], [], np.empty((0, 0))
        else:
            self.rows, self.columns, self.ranks = rows, columns, np.asarray(ranks, dtype=float)
        self.setMinimumHeight(max(200, 40 + 26 * len(self.rows)))
        self.setAccessibleName("Carte de chaleur des rangs")
        self.setToolTip(chr(10).join(
            f"{r} : " + ", ".join(f"{c} {int(v)}" for c, v in zip(self.columns, row, strict=True))
            for r, row in zip(self.rows, self.ranks, strict=True)))  # fmt: skip
        self.update()

    def paintEvent(self, _event: object) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont(theme.UI_FONT, 9))
        if not self.rows:
            painter.setPen(QColor(theme.MUTED))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "Lancez au moins deux méthodes.")  # fmt: skip
            return
        metrics = painter.fontMetrics()
        widest = max(metrics.horizontalAdvance(r) for r in self.rows)
        left, top = float(min(max(90, widest + 16), self.width() * 0.35)), 26.0
        cell_w = (self.width() - left - 8) / len(self.columns)
        cell_h = min(30.0, (self.height() - top - 4) / len(self.rows))
        worst = float(np.nanmax(self.ranks))
        painter.setPen(QColor(theme.TEXT))
        for j, name in enumerate(self.columns):
            text = metrics.elidedText(name, Qt.TextElideMode.ElideMiddle, int(cell_w - 6))
            painter.drawText(QRectF(left + j * cell_w, 0, cell_w, top - 4),
                             Qt.AlignmentFlag.AlignCenter, text)  # fmt: skip
        for i, name in enumerate(self.rows):
            y = top + i * cell_h
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(QRectF(0, y, left - 8, cell_h),
                             Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             metrics.elidedText(name, Qt.TextElideMode.ElideRight,
                                                int(left - 10)))  # fmt: skip
            for j in range(len(self.columns)):
                rank = float(self.ranks[i, j])
                color = rank_color(rank, worst)
                box = QRectF(left + j * cell_w + 1, y + 1, cell_w - 2, cell_h - 2)
                painter.fillRect(box, color)
                painter.setPen(QPen(QColor("#ffffff") if color.lightness() < 140
                                    else QColor(theme.TEXT)))  # fmt: skip
                painter.drawText(box, Qt.AlignmentFlag.AlignCenter, f"{rank:g}")
