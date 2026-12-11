"""Modèles Qt (QAbstractTableModel) branchés sur le contrôleur."""

from __future__ import annotations

import math
from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor, QFont

from mcda_app import theme
from mcda_app.controllers.project import ProjectController
from mcda_core.formatting import fr_number, parse_number
from mcda_core.model import Direction

Index = QModelIndex | QPersistentModelIndex
EDITABLE = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsEditable
READ_ONLY = Qt.ItemFlag.ItemIsSelectable | Qt.ItemFlag.ItemIsEnabled


class _ControllerModel(QAbstractTableModel):
    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        controller.structure_changed.connect(self._reset)
        controller.problem_changed.connect(self._refresh)

    def _reset(self) -> None:
        self.beginResetModel()
        self.endResetModel()

    def _refresh(self) -> None:
        if self.rowCount() and self.columnCount():
            self.dataChanged.emit(
                self.index(0, 0), self.index(self.rowCount() - 1, self.columnCount() - 1)
            )


class AlternativesModel(_ControllerModel):
    HEADERS = ("Code", "Nom", "Description", "Valeurs")

    def rowCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(self.controller.problem.alternatives)

    def columnCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(self.HEADERS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = 0) -> Any:  # noqa: N802
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return None

    def flags(self, index: Index) -> Qt.ItemFlag:
        return EDITABLE if index.column() in (1, 2) else READ_ONLY

    def data(self, index: Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:  # noqa: PLR0911
        alt = self.controller.problem.alternatives[index.row()]
        filled = self.controller.problem.filled_count(index.row())
        total = len(self.controller.problem.criteria)
        if role in (Qt.ItemDataRole.DisplayRole, Qt.ItemDataRole.EditRole):
            return (alt.id, alt.name, alt.description, f"{filled} / {total}")[index.column()]
        if role == Qt.ItemDataRole.ForegroundRole and index.column() == 3 and filled < total:
            return QBrush(QColor(theme.ERROR))
        if role == Qt.ItemDataRole.TextAlignmentRole and index.column() == 3:
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def setData(self, index: Index, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:  # noqa: N802
        code = self.controller.problem.alternatives[index.row()].id
        text = str(value).strip()
        if index.column() == 1 and text:
            return self.controller.rename_alternative(code, name=text)
        if index.column() == 2:
            return self.controller.rename_alternative(code, description=text)
        return False


class CriteriaModel(_ControllerModel):
    HEADERS = ("ID", "Critère", "Unité", "Sens", "Type", "Poids")

    def rowCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(self.controller.problem.criteria)

    def columnCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(self.HEADERS)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = 0) -> Any:  # noqa: N802
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.HEADERS[section]
        return None

    def flags(self, index: Index) -> Qt.ItemFlag:
        return EDITABLE if index.column() in (1, 2, 5) else READ_ONLY

    def data(self, index: Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        c = self.controller.problem.criteria[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            sens = "↑ Maximiser" if c.direction == Direction.MAX else "↓ Minimiser"
            kind = "Qualitatif" if c.is_qualitative else "Quantitatif"
            return (c.id, c.name, c.unit, sens, kind, fr_number(c.weight))[index.column()]
        if role == Qt.ItemDataRole.EditRole:
            return (c.id, c.name, c.unit, "", "", fr_number(c.weight))[index.column()]
        if role == Qt.ItemDataRole.TextAlignmentRole and index.column() == 5:
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def setData(self, index: Index, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:  # noqa: N802
        code = self.controller.problem.criteria[index.row()].id
        text = str(value).strip()
        if index.column() == 1 and text:
            return self.controller.rename_criterion(code, text)
        if index.column() == 2:
            self.controller.update_criterion(code, unit=text)
            return True
        if index.column() == 5:
            try:
                weight = parse_number(text)
            except ValueError as error:
                self.controller.error.emit(str(error))
                return False
            if weight is None:
                return False
            self.controller.update_criterion(code, weight=weight)
            return True
        return False


class MatrixModel(_ControllerModel):
    """Grille alternatives × critères ; les cellules en erreur sont surlignées."""

    def rowCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(self.controller.problem.alternatives)

    def columnCount(self, parent: Index = QModelIndex()) -> int:  # noqa: B008, N802
        return len(self.controller.problem.criteria)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = 0) -> Any:  # noqa: N802
        p = self.controller.problem
        if role != Qt.ItemDataRole.DisplayRole:
            return None
        if orientation == Qt.Orientation.Horizontal:
            c = p.criteria[section]
            direction = "Maximiser" if c.direction == Direction.MAX else "Minimiser"
            meta = f"{direction} · {c.unit}" if c.unit else direction
            return f"{c.name}\n{meta}"
        return p.alternatives[section].name

    def flags(self, index: Index) -> Qt.ItemFlag:
        return EDITABLE

    def data(self, index: Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:  # noqa: PLR0911, PLR0912
        p = self.controller.problem
        criterion = p.criteria[index.column()]
        value = p.value_at(index.row(), index.column())
        if role == Qt.ItemDataRole.DisplayRole:
            if math.isnan(value):
                return "—"
            if criterion.scale:
                for label, score in criterion.scale.items():
                    if score == value:
                        return label
            return fr_number(value)
        if role == Qt.ItemDataRole.EditRole:
            if math.isnan(value):
                return ""
            if criterion.scale:
                for label, score in criterion.scale.items():
                    if score == value:
                        return label
            return fr_number(value)
        if role == Qt.ItemDataRole.TextAlignmentRole:
            if math.isnan(value):
                return int(Qt.AlignmentFlag.AlignCenter)
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        if role == Qt.ItemDataRole.FontRole:
            font = QFont(theme.MONO_FONT)
            font.setStyleHint(QFont.StyleHint.Monospace)
            return font
        if role == Qt.ItemDataRole.ForegroundRole and math.isnan(value):
            return QBrush(QColor(theme.ERROR))
        if role == Qt.ItemDataRole.BackgroundRole:
            level = self._issue_level(index.row(), index.column())
            if level == "BLOQUANT":
                return QBrush(QColor(theme.ERROR_BG))
            if level == "AVERTISSEMENT":
                return QBrush(QColor(theme.WARNING_BG))
        if role == Qt.ItemDataRole.ToolTipRole:
            return "\n".join(i.message for i in self._issues(index.row(), index.column())) or None
        return None

    def setData(self, index: Index, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:  # noqa: N802
        p = self.controller.problem
        alt, crit = p.alternatives[index.row()], p.criteria[index.column()]
        text = str(value).strip()
        try:
            parsed: float | str | None = (
                text if crit.scale and text in crit.scale else parse_number(text)
            )
            self.controller.set_value(alt.id, crit.id, parsed)
        except ValueError as error:
            self.controller.error.emit(str(error))
            return False
        return True

    def _issues(self, row: int, column: int) -> list[Any]:
        p = self.controller.problem
        alt, crit = p.alternatives[row].id, p.criteria[column].id
        return [
            i
            for i in self.controller.report.issues
            if i.alternative_id == alt and i.criterion_id == crit
        ]

    def _issue_level(self, row: int, column: int) -> str | None:
        levels = {i.level.value for i in self._issues(row, column)}
        for level in ("BLOQUANT", "AVERTISSEMENT"):
            if level in levels:
                return level
        return None
