"""Application shell components: collapsible deep-navy sidebar, step navigator, and inspector."""

from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (
    QButtonGroup,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QScrollArea,
    QStackedWidget,
    QToolButton,
    QTreeWidget,
    QTreeWidgetItem,
    QUndoView,
    QVBoxLayout,
    QWidget,
)

from mcda_app import theme
from mcda_app.controllers.project import ProjectController, StepState
from mcda_app.i18n import tr
from mcda_app.icons import icon
from mcda_core.formatting import fr_number
from mcda_core.model import ProblemKind

STATE_ICONS: dict[StepState, tuple[str, str]] = {
    StepState.TODO: ("circle", "#64748B"),
    StepState.VALID: ("ok", "#34D399"),
    StepState.WARNING: ("warn", "#FBBF24"),
    StepState.ERROR: ("err", "#F87171"),
}
SEVERITY = [StepState.TODO, StepState.VALID, StepState.WARNING, StepState.ERROR]

# (numéro, titre du groupe, [(clé d'étape, titre de l'écran)])
STEPS: tuple[tuple[str, str, tuple[tuple[str, str], ...]], ...] = (
    ("1", "Problème", (("problem", "Problème"),)),
    ("2", "Alternatives", (("alternatives", "Alternatives"),)),
    ("3", "Critères", (("criteria", "Critères"),)),
    ("4", "Pondération", (("weighting", "Pondération"),)),
    ("5", "Matrice", (("matrix", "Matrice"),)),
    (
        "6",
        "Analyse",
        (
            ("parameters", "Paramètres"),
            ("results", "Résultats"),
            ("comparison", "Comparaison"),
            ("sensitivity", "Sensibilité"),
            ("uncertainty", "Incertitude"),
            ("tree", "Arbre"),
        ),
    ),
    ("7", "Sortie", (("report", "Rapport"),)),
)

# Contextual visibility per ProblemKind
VISIBLE_BY_KIND: dict[ProblemKind, set[str]] = {
    ProblemKind.MULTICRITERIA: {
        "home",
        "problem",
        "alternatives",
        "criteria",
        "weighting",
        "matrix",
        "parameters",
        "results",
        "comparison",
        "sensitivity",
        "report",
    },
    ProblemKind.UNCERTAINTY: {
        "home",
        "problem",
        "alternatives",
        "criteria",
        "matrix",
        "uncertainty",
        "report",
    },
    ProblemKind.RISK: {
        "home",
        "problem",
        "tree",
        "report",
    },
}


def state_icon(state: StepState) -> QIcon:
    name, color = STATE_ICONS[state]
    return icon(name, color)


class StepNavigator(QTreeWidget):
    """Contextual step explorer: click or Enter navigates to the screen."""

    page_requested = Signal(str)  # clé d'étape, ou "home"

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.setObjectName("explorer")
        self.setColumnCount(2)
        self.setHeaderHidden(True)
        self.setIndentation(12)
        self.setAccessibleName("Étapes du problème")
        self.items: dict[str, QTreeWidgetItem] = {}
        self.groups: list[tuple[QTreeWidgetItem, tuple[str, ...]]] = []

        self.root = QTreeWidgetItem(self, [controller.problem.name])
        self.root.setIcon(0, icon("folder", theme.SIDEBAR_TEXT))
        home = QTreeWidgetItem(self.root, ["Accueil"])
        home.setIcon(0, icon("home", theme.SIDEBAR_TEXT))
        home.setData(0, Qt.ItemDataRole.UserRole, "home")
        self.items["home"] = home

        for number, group_title, pages in STEPS:
            if len(pages) == 1:
                key, title = pages[0]
                item = QTreeWidgetItem(self.root, [title])
                item.setData(0, Qt.ItemDataRole.UserRole, key)
                self.items[key] = item
                self.groups.append((item, (key,)))
            else:
                group = QTreeWidgetItem(self.root, [group_title])
                group.setFlags(Qt.ItemFlag.ItemIsEnabled)
                group.setForeground(0, QColor(theme.SIDEBAR_MUTED))
                for key, title in pages:
                    child = QTreeWidgetItem(group, [title])
                    child.setData(0, Qt.ItemDataRole.UserRole, key)
                    self.items[key] = child
                self.groups.append((group, tuple(k for k, _t in pages)))
                group.setExpanded(True)
            self.groups[-1][0].setData(1, Qt.ItemDataRole.UserRole, number)

        self.root.setExpanded(True)
        self.header().setStretchLastSection(False)
        self.header().setSectionResizeMode(0, self.header().ResizeMode.Stretch)
        self.header().setSectionResizeMode(1, self.header().ResizeMode.ResizeToContents)
        self.itemClicked.connect(self._clicked)
        self.itemActivated.connect(self._clicked)
        for signal in (
            controller.problem_changed,
            controller.params_changed,
            controller.tree_changed,
        ):
            signal.connect(self.refresh)  # fmt: skip
        controller.validation_changed.connect(lambda _r: self.refresh())
        controller.results_changed.connect(lambda _r: self.refresh())
        controller.uncertainty_changed.connect(lambda _r: self.refresh())
        self.refresh()

    def _clicked(self, item: QTreeWidgetItem) -> None:
        key = item.data(0, Qt.ItemDataRole.UserRole)
        if key:
            self.page_requested.emit(str(key))

    def select(self, key: str) -> None:
        item = self.items.get(key)
        if item is not None and self.currentItem() is not item:
            self.blockSignals(True)
            self.setCurrentItem(item)
            self.blockSignals(False)

    def refresh(self) -> None:
        c, p = self.controller, self.controller.problem
        self.root.setText(0, p.name)
        allowed = VISIBLE_BY_KIND.get(p.kind, VISIBLE_BY_KIND[ProblemKind.MULTICRITERIA])
        badges = {
            "alternatives": str(len(p.alternatives)),
            "criteria": str(len(p.criteria)),
            "matrix": f"{len(p.alternatives)}×{len(p.criteria)}",
            "results": str(len(c.results)) if c.results else "",
        }
        for key, item in self.items.items():
            if key == "home":
                continue
            item.setHidden(key not in allowed)
            state = c.step_state(key)
            item.setIcon(0, state_icon(state))
            item.setText(1, badges.get(key, ""))
            item.setForeground(1, QColor(theme.SIDEBAR_MUTED))
            item.setToolTip(0, f"{item.text(0)} — {state.value}")
            item.setData(0, Qt.ItemDataRole.AccessibleDescriptionRole, state.value)
        for group, keys in self.groups:
            if len(keys) > 1:
                visible_keys = [k for k in keys if k in allowed]
                group.setHidden(not visible_keys)
                if visible_keys:
                    worst = max((c.step_state(k) for k in visible_keys), key=SEVERITY.index)
                    group.setIcon(0, state_icon(worst))


class SavedProblems(QListWidget):
    """Saved problems from the SQLite database: double-click or Enter opens."""

    open_requested = Signal(str)

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.setObjectName("sideList")
        self.setAccessibleName("Problèmes enregistrés")
        self.itemActivated.connect(self._open)
        controller.saved.connect(lambda _m: self.refresh())
        self.refresh()

    def refresh(self) -> None:
        self.clear()
        summaries = self.controller.repository.summaries()
        if not summaries:
            item = QListWidgetItem("Aucun problème enregistré.")
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.addItem(item)
        for s in summaries:
            item = QListWidgetItem(
                icon("folder", theme.SIDEBAR_TEXT),
                f"{s.name}\n{s.alternatives} × {s.criteria}",
            )
            item.setData(Qt.ItemDataRole.UserRole, s.id)
            item.setToolTip(f"Créé le {s.created_at:%d/%m/%Y} · {s.runs} calcul(s)")
            self.addItem(item)

    def _open(self, item: QListWidgetItem) -> None:
        problem_id = item.data(Qt.ItemDataRole.UserRole)
        if problem_id:
            self.open_requested.emit(str(problem_id))


class RunHistory(QListWidget):
    """Saved calculation runs for the currently open problem."""

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.setObjectName("sideList")
        self.setAccessibleName("Historique des calculs")
        controller.results_changed.connect(lambda _r: self.refresh())
        controller.problem_changed.connect(self.refresh)
        self.refresh()

    def refresh(self) -> None:
        self.clear()
        runs = self.controller.repository.runs(self.controller.problem.id)
        if not runs:
            item = QListWidgetItem(
                "Aucun calcul enregistré.\nEnregistrez le problème (Ctrl+S) "
                "pour garder l'historique de ses calculs."
            )
            item.setFlags(Qt.ItemFlag.NoItemFlags)
            self.addItem(item)
            return
        for run_id, method, when in sorted(runs, key=lambda r: r[2], reverse=True):
            label = f"#{run_id}  {method}\n{when:%d/%m/%Y %H:%M}"
            self.addItem(QListWidgetItem(icon("run", theme.SIDEBAR_TEXT), label))


class SidePanel(QWidget):
    """Collapsible deep-navy sidebar with compact activity rail and stacked view."""

    def __init__(self, panels: list[tuple[str, str, QWidget]]) -> None:
        super().__init__()
        self.setObjectName("sideShell")
        bar = QWidget()
        bar.setObjectName("activityBar")
        bar_layout = QVBoxLayout(bar)
        bar_layout.setContentsMargins(0, 6, 0, 6)
        bar_layout.setSpacing(4)

        self.stack = QStackedWidget()
        self.titles: list[str] = []
        self.buttons = QButtonGroup(self)

        self.body = QWidget()
        self.body.setObjectName("sidePanel")
        body_layout = QVBoxLayout(self.body)
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)
        self.title = QLabel()
        self.title.setObjectName("paneTitle")
        body_layout.addWidget(self.title)
        body_layout.addWidget(self.stack, 1)

        for index, (title, icon_name, widget) in enumerate(panels):
            button = QToolButton()
            button.setObjectName("activity")
            button.setIcon(icon(icon_name, theme.SIDEBAR_TEXT, 20))
            button.setCheckable(True)
            button.setToolTip(title)
            button.setAccessibleName(title)
            self.buttons.addButton(button, index)
            bar_layout.addWidget(button)
            self.stack.addWidget(widget)
            self.titles.append(title)

        bar_layout.addStretch(1)
        self.buttons.idClicked.connect(self._on_panel_clicked)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(bar)
        layout.addWidget(self.body, 1)
        self.setMinimumWidth(40)
        self._collapsed = False
        self.show_panel(0)

    def _on_panel_clicked(self, index: int) -> None:
        if self._collapsed:
            self.set_collapsed(False)
        self.show_panel(index)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.body.setVisible(not collapsed)
        if collapsed:
            self.setMaximumWidth(42)
            self.setMinimumWidth(42)
        else:
            self.setMaximumWidth(420)
            self.setMinimumWidth(210)

    def is_collapsed(self) -> bool:
        return self._collapsed

    def show_panel(self, index: int) -> None:
        self.stack.setCurrentIndex(index)
        self.title.setText(self.titles[index].upper())
        button = self.buttons.button(index)
        if button is not None:
            button.setChecked(True)


class Inspector(QScrollArea):
    """Optional contextual inspector drawer (hidden by default; F9 to toggle)."""

    SHORTCUTS = (
        ("Ctrl+N", "nouveau problème"),
        ("Ctrl+O", "ouvrir"),
        ("Ctrl+S", "enregistrer"),
        ("Ctrl+I", "importer Excel, CSV, JSON"),
        ("Ctrl+B", "réduire/déplier la barre latérale"),
        ("F7", "vérifier les données"),
        ("F5", "lancer les méthodes"),
        ("Ctrl+P", "exporter le rapport PDF"),
        ("Ctrl+0…9", "aller à une étape"),
        ("F9", "afficher/masquer l'inspecteur"),
    )

    def __init__(self, controller: ProjectController) -> None:
        super().__init__()
        self.controller = controller
        self.setObjectName("inspector")
        self.setWidgetResizable(True)
        self.setMinimumWidth(240)
        self.setAccessibleName("Panneau d'information")
        body = QWidget()
        body.setObjectName("inspector")
        self.layout_ = QVBoxLayout(body)
        self.layout_.setContentsMargins(14, 6, 14, 14)
        self.layout_.setSpacing(4)
        self.ranking = self._section("Classement agrégé")
        self.agreement = self._section("Accord entre méthodes")
        self.params = self._section("Paramètres")
        self._title("Historique des modifications")
        history = QUndoView(controller.undo_stack)
        history.setEmptyLabel("Problème ouvert")
        history.setMinimumHeight(140)
        history.setAccessibleName("Historique des modifications : cliquer pour revenir à un état")
        self.layout_.addWidget(history)
        tips = self._section("Raccourcis")
        tips.setText(
            "<table cellpadding='1'>"
            + "".join(
                f"<tr><td><b>{key}</b></td><td>&nbsp;{text}</td></tr>"
                for key, text in self.SHORTCUTS
            )
            + "</table>"
        )
        self.layout_.addStretch(1)
        self.setWidget(body)
        controller.results_changed.connect(lambda _r: self.refresh())
        controller.params_changed.connect(self.refresh)
        controller.problem_changed.connect(self.refresh)
        self.refresh()

    def _title(self, text: str) -> None:
        label = QLabel(text.upper())
        label.setObjectName("inspectorTitle")
        self.layout_.addWidget(label)

    def _section(self, title: str) -> QLabel:
        self._title(title)
        label = QLabel()
        label.setTextFormat(Qt.TextFormat.RichText)
        label.setWordWrap(True)
        label.setTextInteractionFlags(
            Qt.TextInteractionFlag.TextSelectableByKeyboard
            | Qt.TextInteractionFlag.TextSelectableByMouse
        )
        self.layout_.addWidget(label)
        return label

    def refresh(self) -> None:
        c = self.controller
        names = {a.id: a.name for a in c.problem.alternatives}
        cons = c.consensus
        muted = f"<span style='color:{theme.MUTED}'>"
        if cons is None:
            self.ranking.setText(f"{muted}{tr('Lancez au moins deux méthodes (F5).')}</span>")
            self.agreement.setText(f"{muted}—</span>")
        else:
            rows = []
            for alternative in cons.order:
                i = cons.alternative_ids.index(alternative)
                color = theme.CHART_SERIES[(cons.final_ranks[i] - 1) % len(theme.CHART_SERIES)]
                rows.append(
                    f"<tr><td>{cons.final_ranks[i]}</td>"
                    f"<td><span style='color:{color}'>■</span> "
                    f"{names.get(alternative, alternative)}"
                    f"</td><td align='right'>{fr_number(cons.mean_rank[i], 1)}</td></tr>"
                )
            self.ranking.setText(
                "<table width='100%' cellpadding='2'>" + "".join(rows) + "</table>"
            )
            k = len(cons.methods)
            off = ~np.eye(k, dtype=bool)
            same_first = int(np.max(cons.first_votes)) if k else 0
            self.agreement.setText(
                f"<table width='100%' cellpadding='2'>"
                f"<tr><td>{tr('Spearman ρ moyen')}</td><td align='right'>"
                f"{fr_number(float(cons.spearman[off].mean()), 2)}</td></tr>"
                f"<tr><td>{tr('Kendall τ moyen')}</td><td align='right'>"
                f"{fr_number(float(cons.agreement[off].mean()), 2)}</td></tr>"
                f"<tr><td>{tr('1er identique')}</td><td align='right'>{same_first} / {k}</td></tr>"
                f"<tr><td>{tr('Consensus')}</td><td align='right'>"
                f"{fr_number(cons.consensus_level * 100, 0)} %</td></tr></table>"
            )
        e = c.electre_params
        symbols = {
            "c_minus": "c⁻",
            "c_zero": "c⁰",
            "c_plus": "c⁺",
            "d_loose": "d¹",
            "d_strict": "d²",
        }
        thresholds = " · ".join(
            f"{symbols.get(key, key)} {fr_number(value, 2)}" for key, value in e.items()
        )
        weighting = "AHP" if c.ahp_pairwise is not None else tr("saisie directe")
        self.params.setText(
            "<table width='100%' cellpadding='2'>"
            f"<tr><td>{tr('Normalisation')}</td><td align='right'>{c.normalization}</td></tr>"
            f"<tr><td>{tr('Pondération')}</td><td align='right'>{weighting}</td></tr>"
            f"<tr><td>AHP</td><td align='right'>{c.ahp_method}</td></tr>"
            f"<tr><td>{tr('Hurwicz α')}</td><td align='right'>{fr_number(c.alpha, 2)}</td></tr>"
            f"</table>{muted}ELECTRE II : {thresholds}</span>"
        )
