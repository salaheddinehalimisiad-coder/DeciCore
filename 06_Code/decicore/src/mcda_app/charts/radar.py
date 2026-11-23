"""Radar des profils : performance normalisée (0 à 1, 1 = meilleur) de chaque alternative."""

from __future__ import annotations

import math
from collections.abc import Callable

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QFont, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from mcda_app import theme
from mcda_core.formatting import fr_number

MAX_SERIES = 8  # au-delà, le radar devient illisible : on montre les mieux classées


class RadarChart(QWidget):
    """Une branche par critère, un polygone par alternative (min-max : 1 = meilleure valeur)."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(320, 280)
        self.axes: list[str] = []
        self.series: list[tuple[str, np.ndarray]] = []
        self.title = "Profils normalisés"

    def show_profiles(
        self, axes: list[str], names: list[str], values: np.ndarray | None, order: list[int]
    ) -> None:
        """``values`` : m × n dans [0, 1] ; ``order`` : indices des alternatives à tracer."""
        if values is None or not axes or values.size == 0:
            self.axes, self.series = [], []
        else:
            self.axes = axes
            self.series = [(names[i], np.asarray(values[i], dtype=float))
                           for i in order[:MAX_SERIES]]  # fmt: skip
        summary = chr(10).join(
            f"{name} : " + ", ".join(f"{a} {fr_number(float(v), 2)}"
                                    for a, v in zip(self.axes, values, strict=True))
            for name, values in self.series)  # fmt: skip
        self.setToolTip(summary)
        self.setAccessibleName("Radar des profils normalisés")
        self.setAccessibleDescription(summary)
        self.update()

    def paintEvent(self, _event: object) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setFont(QFont(theme.UI_FONT, 9))
        if len(self.axes) < 3:  # noqa: PLR2004 — un radar exige au moins trois axes
            painter.setPen(QColor(theme.MUTED))
            message = "Radar : au moins 3 critères et une matrice complète."
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, message)
            return
        metrics = painter.fontMetrics()
        # légende à droite si la place le permet, sinon sous le radar (panneau étroit)
        side_legend = self.width() >= 620  # noqa: PLR2004
        legend_w = 190.0 if side_legend else 0.0
        legend_h = 0.0 if side_legend else 20.0 * ((len(self.series) + 1) // 2) + 6
        area_w = self.width() - legend_w
        area_top, area_bottom = 22.0, self.height() - 22.0 - legend_h
        cx = area_w / 2
        cy = (area_top + area_bottom) / 2
        widest = max(metrics.horizontalAdvance(a) for a in self.axes)
        label_w = float(min(widest + 4, max(60.0, area_w * 0.22)))
        radius = max(30.0, min(area_w / 2 - label_w - 10, (area_bottom - area_top) / 2 - 24))
        n = len(self.axes)

        def point(k: int, value: float) -> QPointF:
            angle = -math.pi / 2 + 2 * math.pi * k / n
            return QPointF(cx + radius * value * math.cos(angle),
                           cy + radius * value * math.sin(angle))  # fmt: skip

        painter.setPen(QColor(theme.TEXT))
        painter.drawText(QRectF(0, 0, self.width(), 18), Qt.AlignmentFlag.AlignLeft, self.title)
        grid = QPen(QColor("#e4e4de"))
        for level in (0.25, 0.5, 0.75, 1.0):
            painter.setPen(grid)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPolygon(QPolygonF([point(k, level) for k in range(n)]))
        self._draw_axes(painter, grid, point, label_w)
        for s, (name, values) in enumerate(self.series):
            color = QColor(theme.CHART_SERIES[s % len(theme.CHART_SERIES)])
            fill = QColor(color)
            fill.setAlpha(45 if s == 0 else 18)
            painter.setPen(QPen(color, 2.6 if s == 0 else 1.4))
            painter.setBrush(QBrush(fill))
            clipped = np.clip(np.nan_to_num(values), 0.0, 1.0)
            painter.drawPolygon(QPolygonF([point(k, float(v)) for k, v in enumerate(clipped)]))
            if side_legend:
                x, y, width = self.width() - legend_w + 6, 26.0 + s * 20, legend_w - 30
            else:  # deux colonnes sous le radar
                width = self.width() / 2 - 30
                x = 6 + (s % 2) * self.width() / 2
                y = area_bottom + 4 + (s // 2) * 20
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.fillRect(QRectF(x, y + 4, 12, 3), color)
            painter.setPen(QColor(theme.TEXT))
            label = metrics.elidedText(name, Qt.TextElideMode.ElideRight, int(width))
            painter.drawText(QPointF(x + 18, y + 10), label)
        painter.setPen(QColor(theme.MUTED))
        painter.drawText(
            QRectF(0, self.height() - 18, self.width(), 16),
            Qt.AlignmentFlag.AlignLeft,
            "Min-max par critère : 1 = meilleure valeur, 0 = moins bonne.",
        )

    def _draw_axes(
        self, painter: QPainter, grid: QPen, point: Callable[[int, float], QPointF], label_w: float
    ) -> None:
        """Rayons et noms des critères, placés selon leur côté pour ne pas se chevaucher."""
        metrics = painter.fontMetrics()
        n = len(self.axes)
        cx, cy = point(0, 0.0).x(), point(0, 0.0).y()
        for k, label in enumerate(self.axes):
            painter.setPen(grid)
            painter.drawLine(QPointF(cx, cy), point(k, 1.0))
            angle = -math.pi / 2 + 2 * math.pi * k / n
            tip = point(k, 1.0)
            cos, sin = math.cos(angle), math.sin(angle)
            text = metrics.elidedText(label, Qt.TextElideMode.ElideRight, int(label_w))
            if cos > 0.25:  # à droite : texte aligné à gauche, collé à la pointe
                box = QRectF(tip.x() + 6, tip.y() - 9, label_w, 18)
                align = Qt.AlignmentFlag.AlignLeft
            elif cos < -0.25:  # à gauche : aligné à droite
                box = QRectF(tip.x() - 6 - label_w, tip.y() - 9, label_w, 18)
                align = Qt.AlignmentFlag.AlignRight
            else:  # en haut ou en bas : centré
                dy = -22 if sin < 0 else 4
                box = QRectF(tip.x() - label_w / 2, tip.y() + dy, label_w, 18)
                align = Qt.AlignmentFlag.AlignHCenter
            painter.setPen(QColor(theme.TEXT))
            painter.drawText(box, align | Qt.AlignmentFlag.AlignVCenter, text)
