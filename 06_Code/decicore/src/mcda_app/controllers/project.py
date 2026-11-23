"""Contrôleur du problème ouvert : unique point d'accès des écrans au cœur de calcul (MVC)."""

from __future__ import annotations

import copy
import pickle
import tempfile
import time
import uuid
from datetime import datetime
from enum import StrEnum
from pathlib import Path

import numpy as np
from PySide6.QtCore import QObject, Signal
from PySide6.QtGui import QUndoStack

from mcda_app.controllers.history import undoable
from mcda_app.export import svg_to_png
from mcda_core.aggregation import Consensus, consensus
from mcda_core.io import ProblemSettings, SqliteRepository
from mcda_core.io.catalog import BY_KEY, BY_TITLE, Dataset
from mcda_core.io.csv_import import read_csv
from mcda_core.io.excel_import import read_workbook
from mcda_core.io.json_io import export_results_json, load_problem_json, save_problem_json
from mcda_core.methods import MCDAMethod, MethodRegistry, MethodResult
from mcda_core.methods.ahp import PRIORITY_METHODS, check_pairwise, priorities
from mcda_core.methods.electre import DEFAULTS as ELECTRE_DEFAULTS
from mcda_core.model import Alternative, Criterion, Direction, Problem, ProblemKind
from mcda_core.normalization import NORMALIZERS
from mcda_core.recommendation import Recommendation, recommend
from mcda_core.recommendation.report import ReportData
from mcda_core.risk import Node, evaluate
from mcda_core.risk.diagram import tree_svg
from mcda_core.sensitivity import (
    CriticalWeight,
    DecisionInputs,
    RobustnessResult,
    SweepResult,
    critical_weights,
    monte_carlo,
    weight_sweep,
)
from mcda_core.uncertainty import UncertaintyReport, analyse
from mcda_core.validation import ValidationReport, Validator
from mcda_core.weighting import EntropyWeights, entropy_weights


class StepState(StrEnum):
    """État d'une étape dans la barre de navigation (§ 11 du cahier des charges)."""

    TODO = "à faire"
    VALID = "valide"
    WARNING = "à vérifier"
    ERROR = "erreur"


# règles de validation qui concernent chaque étape (V-01 et V-02 : selon la cible de l'erreur)
STEP_RULES = {
    "alternatives": {"V-01", "V-02"},
    "criteria": {"V-01", "V-02", "V-07"},
    "weighting": {"V-05", "V-06", "V-10"},
    "matrix": {"V-03", "V-04", "V-08", "V-09", "V-13", "V-14"},
    "parameters": {"V-11"},
}

IMPORT_FORMATS = (
    "Problèmes (*.xlsx *.csv *.json);;Classeur Excel (*.xlsx);;CSV (*.csv);;JSON (*.json)"
)

FIELD_LABELS = {
    "name": "nom",
    "description": "description",
    "decision_maker": "décideur",
    "created_at": "date",
}


class ProjectController(QObject):
    """Garde le problème courant, le valide après chaque modification et lance les méthodes."""

    problem_changed = Signal()
    structure_changed = Signal()  # ajout ou suppression d'alternatives / critères
    validation_changed = Signal(object)  # ValidationReport
    results_changed = Signal(list)  # list[MethodResult]
    params_changed = Signal()
    uncertainty_changed = Signal(object)  # UncertaintyReport | None
    tree_changed = Signal()
    saved = Signal(str)
    error = Signal(str)  # saisie refusée (nom en double…), affichée dans la barre d'état

    def __init__(self, database: str | Path = "decicore.db") -> None:
        super().__init__()
        self.repository = SqliteRepository(database)
        self.problem = Problem(name="Nouveau problème")
        self.normalization = "min-max"
        self.results: list[MethodResult] = []
        self.consensus: Consensus | None = None
        self.method_errors: dict[str, str] = {}  # méthodes non calculées et leur raison
        self.electre_params: dict[str, float] = dict(ELECTRE_DEFAULTS)
        self.ahp_pairwise: np.ndarray | None = None  # matrice de Saaty des critères
        self.ahp_alternatives: list[np.ndarray | None] | None = None  # une matrice par critère
        self.ahp_method = "vecteur propre"
        self.dataset: Dataset | None = None  # jeu du catalogue chargé, pour sa provenance
        self.alpha = 0.5  # coefficient d'optimisme de Hurwicz
        self.gains = True  # la matrice contient des gains (sinon des coûts)
        self.uncertainty: UncertaintyReport | None = None
        self.tree: Node | None = None
        self.report = ValidationReport()
        self.run_log: list[tuple[str, str, str]] = []  # (heure, niveau, texte) du dernier calcul
        self.last_run: datetime | None = None
        self.report_generated = False
        self.dirty = False
        self.undo_stack = QUndoStack(self)
        self.history_depth = 0  # > 0 pendant une modification ou une restauration
        self.undo_stack.cleanChanged.connect(self._clean_changed)

    # ---------- cycle de vie
    def new_problem(self, kind: ProblemKind = ProblemKind.MULTICRITERIA) -> None:
        """Problème vide du type choisi (multicritère, incertitude ou risque)."""
        self._replace(Problem(name="Nouveau problème", kind=kind), ProblemSettings())

    def load_sample(self, name: str = "supplier") -> None:
        """Charge un jeu du catalogue (clé ou titre) avec son arbre et ses réglages AHP."""
        dataset = BY_KEY.get(name) or BY_TITLE.get(name)
        if dataset is None:
            raise KeyError(f"Jeu de données inconnu : {name}")
        settings = ProblemSettings(
            ahp_method=dataset.ahp_method,
            ahp_criteria=dataset.ahp_criteria() if dataset.ahp_criteria else None,
            ahp_alternatives=dataset.ahp_alternatives() if dataset.ahp_alternatives else None,
            tree=dataset.tree() if dataset.tree else None,
            dataset_key=dataset.key,
        )  # les poids AHP sont déjà calculés dans le problème du jeu
        self._replace(dataset.problem(), settings)

    def import_excel(self, path: str | Path) -> None:
        """Ouvre un problème lu dans un classeur ; il reste à enregistrer.

        Lève ExcelImportError (toutes les erreurs) sans rien changer au problème courant."""
        problem = read_workbook(path)
        self._replace(problem, ProblemSettings())
        self.dirty = True  # pas encore dans la base
        self.problem_changed.emit()

    def import_file(self, path: str | Path) -> None:
        """Importe un problème complet depuis Excel, CSV ou JSON selon l'extension (EF-06).

        Lève ExcelImportError ou DataImportError (toutes les erreurs) sans rien changer."""
        suffix = Path(path).suffix.casefold()
        if suffix in {".xlsx", ".xlsm"}:
            self.import_excel(path)
            return
        if suffix == ".csv":
            problem, settings = read_csv(path), ProblemSettings()
        elif suffix == ".json":
            problem, loaded = load_problem_json(path)
            settings = loaded or ProblemSettings()
        else:
            raise ValueError(f"Format non pris en charge : {suffix or 'sans extension'}")
        self._replace(problem, settings)
        self.dirty = True  # pas encore dans la base
        self.problem_changed.emit()

    def export_problem_json(self, path: str | Path) -> Path:
        """Enregistre le problème et ses réglages dans un fichier JSON réimportable."""
        return save_problem_json(path, self.problem, self.settings())

    def export_results_json(self, path: str | Path) -> Path:
        """Résultats, agrégation et recommandation au format JSON (EF-23, ENF-10)."""
        return export_results_json(path, self.report_data())

    def duplicate_problem(self) -> None:
        """Copie le problème ouvert sous un nouvel identifiant (« … (copie) »), à enregistrer."""
        copy_ = copy.deepcopy(self.problem)
        copy_.id = uuid.uuid4().hex
        copy_.name = f"{self.problem.name} (copie)"
        self._replace(copy_, copy.deepcopy(self.settings()))
        self.dirty = True
        self.problem_changed.emit()

    def open_problem(self, problem_id: str) -> None:
        """Rouvre un problème enregistré avec tous ses réglages de méthodes."""
        self._replace(self.repository.load(problem_id), self.repository.load_settings(problem_id))

    def close(self) -> None:
        self.repository.close()

    def save(self) -> None:
        self.repository.save(self.problem, self.settings())
        self.undo_stack.setClean()
        self.dirty = False
        self.saved.emit(self.problem.name)

    def settings(self) -> ProblemSettings:
        """Réglages courants, tels qu'ils sont enregistrés avec le problème."""
        return ProblemSettings(
            normalization=self.normalization,
            electre=dict(self.electre_params),
            ahp_method=self.ahp_method,
            ahp_criteria=self.ahp_pairwise,
            ahp_alternatives=self.ahp_alternatives,
            alpha=self.alpha,
            gains=self.gains,
            tree=self.tree,
            dataset_key=self.dataset.key if self.dataset else None,
        )

    def _replace(self, problem: Problem, settings: ProblemSettings) -> None:
        """Change de problème : tous les réglages viennent de ``settings``, rien ne reste du
        problème précédent, ni son historique d'annulation."""
        self.undo_stack.clear()
        self.problem = problem
        self.results, self.consensus, self.method_errors = [], None, {}
        self.uncertainty = None
        self._apply_settings(settings)
        self.tree_changed.emit()
        self.uncertainty_changed.emit(None)
        self.structure_changed.emit()
        self._changed()
        self.params_changed.emit()
        self.dirty = False
        self.problem_changed.emit()
        self.results_changed.emit(self.results)

    def _apply_settings(self, settings: ProblemSettings) -> None:
        ignored: list[str] = []
        self.normalization = settings.normalization
        if self.normalization not in NORMALIZERS:
            self.normalization = "min-max"
            ignored.append(f"normalisation inconnue « {settings.normalization} »")
        self.electre_params = {**ELECTRE_DEFAULTS, **settings.electre}
        try:
            MethodRegistry.get("ELECTRE II", **self.electre_params)
        except ValueError:
            self.electre_params = dict(ELECTRE_DEFAULTS)
            ignored.append("seuils ELECTRE II incohérents (valeurs par défaut rétablies)")
        known = settings.ahp_method in PRIORITY_METHODS
        self.ahp_method = settings.ahp_method if known else "vecteur propre"
        n, m = len(self.problem.criteria), len(self.problem.alternatives)
        self.ahp_pairwise = settings.ahp_criteria
        if self.ahp_pairwise is not None and self.ahp_pairwise.shape != (n, n):
            self.ahp_pairwise = None
            ignored.append("matrice AHP des critères (taille différente du nombre de critères)")
        self.ahp_alternatives = settings.ahp_alternatives
        if self.ahp_alternatives is not None and (
            len(self.ahp_alternatives) != n
            or any(a is not None and a.shape != (m, m) for a in self.ahp_alternatives)
        ):
            self.ahp_alternatives = None
            ignored.append("matrices AHP des alternatives (taille différente)")
        self.alpha, self.gains = settings.alpha, settings.gains
        self.dataset = BY_KEY.get(settings.dataset_key) if settings.dataset_key else None
        self.tree = _evaluated(settings.tree)
        if ignored:
            self.error.emit("Réglages ignorés à l'ouverture : " + " ; ".join(ignored))

    # ---------- annuler / rétablir
    def memento(self) -> bytes:
        """Instantané du problème et de ses réglages (usage interne, jamais lu d'un fichier)."""
        return pickle.dumps((self.problem, self.settings().to_json()))

    def restore(self, memento: bytes) -> None:
        """Remet un instantané : appelé par l'historique (annuler / rétablir)."""
        problem, settings = pickle.loads(memento)  # noqa: S301 - produit par memento()
        self.history_depth += 1  # les écrans qui se resynchronisent ne créent pas d'étape
        try:
            self.problem = problem
            self.results, self.consensus, self.method_errors = [], None, {}
            self.uncertainty = None
            self._apply_settings(ProblemSettings.from_json(settings))
            self.tree_changed.emit()
            self.uncertainty_changed.emit(None)
            self.structure_changed.emit()
            self._changed()
            self.params_changed.emit()
            self.results_changed.emit(self.results)
        finally:
            self.history_depth -= 1

    def _clean_changed(self, clean: bool) -> None:
        """Revenir, par annulation, à l'état enregistré : plus rien à enregistrer."""
        if clean:
            self.dirty = False
            self.problem_changed.emit()

    def _alternative_name(self, code: str) -> str:
        return next((a.name for a in self.problem.alternatives if a.id == code), code)

    def _criterion_name(self, code: str) -> str:
        return next((c.name for c in self.problem.criteria if c.id == code), code)

    # ---------- édition
    METADATA = frozenset({"name", "description", "decision_maker", "created_at"})

    @undoable(
        lambda self, **f: "modification de " + ", ".join(FIELD_LABELS.get(k, k) for k in f),
        merge=lambda **f: "metadata:" + ",".join(sorted(f)),
    )
    def update_metadata(self, **fields: object) -> None:
        """Nom, description, décideur, date : n'influencent aucun calcul, donc les résultats
        sont conservés (seul le titre et le rapport changent)."""
        unknown = set(fields) - self.METADATA
        if unknown:
            raise ValueError(f"Champ descriptif inconnu : {', '.join(sorted(unknown))}")
        for key, value in fields.items():
            setattr(self.problem, key, value)
        self.dirty = True
        self.problem_changed.emit()

    @undoable("changement du type de problème")
    def set_kind(self, kind: ProblemKind) -> None:
        """Changer de famille de problème change les calculs possibles : résultats effacés."""
        if kind != self.problem.kind:
            self.problem.kind = kind
            self._changed()

    @undoable(lambda self, code, *_a, **_k: f"modification de {self._alternative_name(code)}")
    def rename_alternative(
        self, code: str, name: str | None = None, description: str | None = None
    ) -> bool:
        try:
            self.problem.rename_alternative(code, name, description)
        except ValueError as error:  # DuplicateIdError en hérite
            self.error.emit(str(error))
            return False
        self.dirty = True
        self.problem_changed.emit()
        return True

    @undoable(lambda self, code, *_a: f"renommage de {self._criterion_name(code)}")
    def rename_criterion(self, code: str, name: str) -> bool:
        try:
            self.problem.rename_criterion(code, name)
        except ValueError as error:
            self.error.emit(str(error))
            return False
        self.dirty = True
        self.problem_changed.emit()
        return True

    @undoable("ajout d'une alternative")
    def new_alternative(self) -> None:
        """Ajoute une alternative avec un code et un nom libres (A, B… puis AA, AB…)."""
        used_codes = set(self.problem.alternative_ids)
        used_names = {a.name.casefold() for a in self.problem.alternatives}
        code = next(c for c in _codes() if c not in used_codes)
        name = next(
            n for n in (f"Alternative {code}", *(f"Alternative {code}{i}" for i in range(2, 99)))
            if n.casefold() not in used_names
        )  # fmt: skip
        self.add_alternative(code, name)

    @undoable("ajout d'un critère")
    def new_criterion(self) -> None:
        used_codes = {c.id for c in self.problem.criteria}
        used_names = {c.name.casefold() for c in self.problem.criteria}
        number = next(n for n in range(1, 10_000) if f"C{n}" not in used_codes)
        name = next(
            f"Critère {k}" for k in range(number, 10_000) if f"critère {k}" not in used_names
        )
        self.add_criterion(Criterion(f"C{number}", name, Direction.MAX, 0.0))

    @undoable(lambda self, code, name, *_a: f"ajout de {name}")
    def add_alternative(self, code: str, name: str, description: str = "") -> None:
        self.problem.add_alternative(Alternative(code, name, description))
        self.ahp_alternatives = None  # matrices d'alternatives devenues trop petites
        self.structure_changed.emit()
        self._changed()

    @undoable(lambda self, code: f"suppression de {self._alternative_name(code)}")
    def remove_alternative(self, code: str) -> None:
        self.problem.remove_alternative(code)
        self.ahp_alternatives = None
        self.structure_changed.emit()
        self._changed()

    @undoable(lambda self, criterion: f"ajout du critère {criterion.name}")
    def add_criterion(self, criterion: Criterion) -> None:
        self.problem.add_criterion(criterion)
        self.ahp_pairwise = self.ahp_alternatives = None  # tailles obsolètes
        self.structure_changed.emit()
        self._changed()

    @undoable(lambda self, code: f"suppression du critère {self._criterion_name(code)}")
    def remove_criterion(self, code: str) -> None:
        self.problem.remove_criterion(code)
        self.ahp_pairwise = self.ahp_alternatives = None
        self.structure_changed.emit()
        self._changed()

    @undoable(lambda self, code, **_f: f"modification du critère {self._criterion_name(code)}")
    def update_criterion(self, code: str, **fields: object) -> None:
        """Sens, poids, unité, échelle, paramètres PROMETHEE (le nom passe par rename_criterion)."""
        if "name" in fields:
            raise ValueError("Utiliser rename_criterion pour changer le nom (unicité vérifiée)")
        criterion = self.problem.criterion(code)
        if "weight" in fields:
            self.ahp_pairwise = None  # poids saisis à la main : la matrice AHP ne s'applique plus
        for key, value in fields.items():
            setattr(criterion, key, Direction(str(value)) if key == "direction" else value)
        self._changed()

    @undoable(
        lambda self, alternative, criterion, _value: (
            f"modification de {self._alternative_name(alternative)}"
            f" × {self._criterion_name(criterion)}"
        )
    )
    def set_value(self, alternative: str, criterion: str, value: float | str | None) -> None:
        self.problem.set_value(alternative, criterion, value)
        if self.ahp_alternatives is not None:
            # la colonne modifiée ne correspond plus à sa matrice de comparaison : AHP repasse
            # en mode « rapports des performances » pour ce critère
            j = [c.id for c in self.problem.criteria].index(criterion)
            self.ahp_alternatives[j] = None
        self._changed()

    @undoable("normalisation des poids")
    def normalize_weights(self) -> None:
        total = float(self.problem.weights.sum())
        if total > 0:
            for criterion in self.problem.criteria:
                criterion.weight = criterion.weight / total
            self._changed()

    @undoable("poids par entropie")
    def apply_entropy_weights(self) -> EntropyWeights:
        """Remplace les poids par les poids objectifs de l'entropie de Shannon (EF-10)."""
        result = entropy_weights(self.problem.matrix)  # ValueError si valeur manquante/négative
        for criterion, w in zip(self.problem.criteria, result.weights, strict=True):
            criterion.weight = float(w)
        self.ahp_pairwise = None  # les poids ne viennent plus de la matrice de Saaty
        self._changed()
        self.params_changed.emit()
        return result

    # ---------- calcul
    def validate(self) -> ValidationReport:
        self.report = Validator(self.normalization).validate(self.problem)
        self.validation_changed.emit(self.report)
        return self.report

    def run_methods(self, names: list[str]) -> list[MethodResult]:
        if self.validate().is_blocking:
            raise ValueError("Des erreurs bloquantes empêchent le calcul.")
        p = self.problem
        self.results, self.method_errors = [], {}
        self.last_run = datetime.now()
        stamp = self.last_run.strftime("%H:%M:%S")
        warnings = sum(1 for i in self.report.issues if i.level.name == "WARNING")
        self.run_log = [(stamp, "info", f"Validation : 0 erreur bloquante, {warnings} "
                                        "avertissement(s)")]  # fmt: skip
        for name in names:
            start = time.perf_counter()
            try:  # une méthode inapplicable n'empêche pas les autres de se calculer
                result = MethodRegistry.get(name, **self._method_params(name)).solve(
                    p.matrix, p.weights, p.directions, p.alternative_ids
                )
            except ValueError as error:
                self.method_errors[name] = str(error)
                self.run_log.append((stamp, "error", f"{name} : non calculée ({error})"))
                continue
            elapsed = (time.perf_counter() - start) * 1000
            leader = result.order[0]
            self.run_log.append((stamp, "", f"{name:.<16} {elapsed:6.1f} ms   premier : {leader}"))
            self.results.append(result)
        if not self.results:
            details = " ; ".join(f"{m} : {e}" for m, e in self.method_errors.items())
            raise ValueError(f"Aucune méthode n'a pu être calculée. {details}")
        if self.repository.exists(p.id):  # historique des calculs des problèmes enregistrés
            for result in self.results:
                self.repository.save_run(p, result)
        self.consensus = consensus(self.results) if len(self.results) > 1 else None
        if self.consensus is not None:
            c = self.consensus
            winners = ", ".join(self._alternative_name(w) for w in c.winners)
            self.run_log.append(
                (stamp, "ok", f"Agrégation (rang moyen, Borda, Copeland) : {winners} en tête, "
                              f"consensus {round(c.consensus_level * len(c.methods))}"
                              f"/{len(c.methods)}")
            )  # fmt: skip
        self.results_changed.emit(self.results)
        return self.results

    def step_state(self, step: str) -> StepState:  # noqa: PLR0911 — une branche par étape
        """État d'une étape pour la navigation : à faire, valide, à vérifier ou erreur."""
        p = self.problem
        if step == "problem":
            return StepState.VALID if p.name.strip() else StepState.TODO
        if step in STEP_RULES:
            empty = {
                "alternatives": len(p.alternatives) == 0,
                "criteria": len(p.criteria) == 0,
                "weighting": not p.criteria or float(p.weights.sum()) == 0.0,
                "matrix": not p.alternatives or not p.criteria,
            }.get(step, False)
            if empty:
                return StepState.TODO
            issues = [i for i in self.report.issues if i.code in STEP_RULES[step]
                      and self._concerns(step, i)]  # fmt: skip
            if any(i.level.name == "BLOCKING" for i in issues):
                return StepState.ERROR
            if any(i.level.name == "WARNING" for i in issues):
                return StepState.WARNING
            return StepState.VALID
        done = {
            "results": bool(self.results),
            "comparison": self.consensus is not None,
            "uncertainty": self.uncertainty is not None,
            "tree": self.tree is not None and self.tree.value is not None,
            "report": self.report_generated,
        }
        if step in done:
            return StepState.VALID if done[step] else StepState.TODO
        return StepState.TODO  # sensibilité : analyse facultative, jamais « valide » d'office

    @staticmethod
    def _concerns(step: str, issue: object) -> bool:
        """V-01 / V-02 portent sur les alternatives ou les critères : on suit leur message."""
        code = getattr(issue, "code", "")
        if code not in {"V-01", "V-02"}:
            return True
        message = str(getattr(issue, "message", "")).casefold()
        word = "alternative" if step == "alternatives" else "crit"
        return word in message

    # ---------- paramètres des méthodes
    @undoable("changement de normalisation")
    def set_normalization(self, scheme: str) -> None:
        if scheme not in NORMALIZERS:
            raise ValueError(f"Normalisation inconnue : {scheme} ({', '.join(NORMALIZERS)})")
        self.normalization = scheme
        self.validate()  # V-09 dépend de la normalisation
        self._params_changed()

    @undoable("modification des seuils ELECTRE II")
    def set_electre_params(self, **values: float) -> None:
        candidate = {**self.electre_params, **values}
        MethodRegistry.get("ELECTRE II", **candidate)  # lève ValueError si incohérent
        self.electre_params = candidate
        self._params_changed()

    @undoable("modification de la matrice AHP")
    def set_ahp_pairwise(self, matrix: np.ndarray | None) -> tuple[float, float] | None:
        """Enregistre la matrice des critères, applique ses poids ; renvoie (λmax, CR)."""
        if matrix is None:
            self.ahp_pairwise = None
            self._params_changed()
            return None
        check_pairwise(matrix)
        if matrix.shape != (len(self.problem.criteria),) * 2:
            raise ValueError("La matrice doit avoir une ligne et une colonne par critère")
        weights, lam, _ci, cr = priorities(matrix, self.ahp_method)
        self.ahp_pairwise = np.asarray(matrix, dtype=float)
        for criterion, w in zip(self.problem.criteria, weights, strict=True):
            criterion.weight = float(w)
        self._changed()
        self.params_changed.emit()
        return lam, cr

    @undoable("changement de calcul AHP")
    def set_ahp_method(self, method: str) -> None:
        """Change le calcul des priorités AHP ; réapplique les poids si une matrice existe."""
        priorities(np.eye(2), method)  # lève ValueError si la méthode est inconnue
        self.ahp_method = method
        if self.ahp_pairwise is not None:
            self.set_ahp_pairwise(self.ahp_pairwise)
        else:
            self._params_changed()

    def _params_changed(self) -> None:
        self.dirty = True
        if self.results:
            self.results, self.consensus = [], None
            self.results_changed.emit(self.results)
        self.params_changed.emit()

    # ---------- incertitude, risque, arbre
    def run_uncertainty(self, alpha: float, gains: bool) -> UncertaintyReport:
        """Critères d'incertitude ; espérance aussi si le problème est « dans le risque »
        (les poids des colonnes servent alors de probabilités)."""
        data = self._ready()
        if (alpha, gains) != (self.alpha, self.gains):
            self.alpha, self.gains = alpha, gains
            self.dirty = True  # réglages enregistrés avec le problème
        probabilities = data.weights if self.problem.kind == ProblemKind.RISK else None
        self.uncertainty = analyse(
            data.matrix,
            list(data.alternative_ids),
            alpha=alpha,
            gains=gains,
            probabilities=probabilities,
        )
        self.uncertainty_changed.emit(self.uncertainty)
        return self.uncertainty

    @undoable("modification de l'arbre")
    def set_tree(self, tree: Node | None) -> None:
        self.tree = _evaluated(tree)
        self.dirty = True
        self.tree_changed.emit()

    # ---------- recommandation et rapport
    def method_params(self) -> dict[str, dict[str, object]]:
        return {name: self._method_params(name) for name in MethodRegistry.names()}

    def recommendation(self) -> Recommendation | None:
        if self.consensus is None:
            return None
        return recommend(
            self.problem, self.consensus, method_params=self.method_params(), report=self.report
        )

    def report_data(self, logo: Path | None = None, letterhead: bool = True) -> ReportData:
        self.report_generated = True
        tree = self.tree if self.tree is not None and self.tree.value is not None else None
        image = None
        if tree is not None:
            folder = Path(tempfile.gettempdir()) / "decicore"
            folder.mkdir(exist_ok=True)
            image = svg_to_png(tree_svg(tree), folder / f"arbre_{self.problem.id}.png")
        return ReportData(
            self.problem,
            results=list(self.results),
            consensus=self.consensus,
            recommendation=self.recommendation(),
            uncertainty=self.uncertainty,
            tree=tree,
            tree_image=image,
            logo=logo,
            letterhead=letterhead,
        )

    # ---------- sensibilité
    def _ready(self) -> DecisionInputs:
        if self.validate().is_blocking:
            raise ValueError("Des erreurs bloquantes empêchent le calcul.")
        return DecisionInputs.from_problem(self.problem)

    def sweep(self, method: str, criterion_index: int, span: float | None = None) -> SweepResult:
        """Balayage du poids d'un critère : [0, 1] ou ±``span`` autour du poids actuel."""
        data = self._ready()
        return weight_sweep(self._method(method), data, criterion_index, span=span)

    def prepare(self, method: str) -> tuple[MCDAMethod, DecisionInputs]:
        """Valide les données (fil de l'interface) et fige les entrées d'un calcul en arrière-plan.

        Les entrées sont des copies : modifier le problème pendant le calcul ne le perturbe pas."""
        return self._method(method), self._ready()

    def critical_weights(self, method: str) -> list[CriticalWeight]:
        return critical_weights(self._method(method), self._ready())

    def robustness(
        self, method: str, samples: int, concentration: float | None
    ) -> RobustnessResult:
        data = self._ready()
        return monte_carlo(self._method(method), data, samples=samples, concentration=concentration)

    def _method(self, name: str) -> MCDAMethod:
        return MethodRegistry.get(name, **self._method_params(name))

    def _method_params(self, name: str) -> dict[str, object]:
        criteria = self.problem.criteria
        if name == "SAW":
            return {"normalization": self.normalization}
        if name == "ELECTRE II":
            return dict(self.electre_params)
        if name == "AHP":
            params: dict[str, object] = {
                "priority_method": self.ahp_method,
                "criterion_names": [c.name for c in self.problem.criteria],
            }
            if self.ahp_pairwise is not None:
                params["criteria_pairwise"] = self.ahp_pairwise
            if self.ahp_alternatives is not None:
                params["alternatives_pairwise"] = self.ahp_alternatives
            return params
        if name == "PROMETHEE II":
            return {
                "functions": [c.preference_type for c in criteria],
                "q": [c.q for c in criteria],
                "p": [c.p for c in criteria],
                "s": [c.s for c in criteria],
            }
        return {}

    def _changed(self) -> None:
        """Toute modification des données invalide les résultats (diagramme d'états)."""
        self.dirty = True
        self.report_generated = False
        if self.results:
            self.results, self.consensus, self.method_errors = [], None, {}
            self.results_changed.emit(self.results)  # les écrans effacent leurs tableaux
        if self.uncertainty is not None:
            self.uncertainty = None
            self.uncertainty_changed.emit(None)
        self.validate()
        self.problem_changed.emit()


def _evaluated(tree: Node | None) -> Node | None:
    """Évalue l'arbre s'il est complet ; sinon il reste sans valeur, évalué plus tard."""
    if tree is not None:
        try:
            evaluate(tree)
        except ValueError:
            tree.value = None
    return tree


def _codes() -> list[str]:
    letters = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
    return letters + [a + b for a in letters for b in letters]
