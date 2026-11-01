"""Import d'un problème depuis un classeur Excel (.xlsx).

Format : celui qu'écrit ``excel.export_workbook``, ou un classeur saisi à la main.

- « Critères » (obligatoire) : Nom, Sens, et facultativement Code, Poids, Unité, Échelle
  (« Faible=1; Bon=3 »), Fonction PROMETHEE (1 à 6), q, p, s ;
- « Matrice » (obligatoire) : une ligne par alternative (nom en 1re colonne), une colonne par
  critère, reconnue par son nom ou son code ; cellule vide = valeur manquante ;
- « Alternatives » (facultative) : Code, Nom, Description ;
- « Problème » (facultative) : lignes Problème, Décideur, Date, Description, Type.

Tout le classeur est vérifié avant de créer le problème ; les erreurs sont toutes rapportées
ensemble, avec la feuille, la ligne et la colonne.
"""

from __future__ import annotations

import string
import unicodedata
import zipfile
from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from openpyxl import load_workbook
from openpyxl.styles import Font
from openpyxl.utils.exceptions import InvalidFileException
from openpyxl.workbook.workbook import Workbook
from openpyxl.worksheet.worksheet import Worksheet

from mcda_core.formatting import parse_number
from mcda_core.io.excel import KIND_LABELS, export_workbook
from mcda_core.model import Alternative, Criterion, Direction, Problem
from mcda_core.recommendation.report import ReportData

DIRECTIONS = {
    Direction.MAX: {"max", "maximiser", "maximum", "maximize", "↑", "+"},
    Direction.MIN: {"min", "minimiser", "minimum", "minimize", "↓", "-"},
}
KINDS = {_key: kind for kind, label in KIND_LABELS.items() for _key in (label, kind.value)}


class ExcelImportError(ValueError):
    """Classeur illisible ou incohérent ; ``errors`` liste chaque problème trouvé."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("Import impossible :\n" + "\n".join(f"• {e}" for e in errors))


@dataclass
class _Row:
    number: int  # numéro de ligne dans Excel
    cells: dict[str, Any]  # en-tête normalisé → valeur


def read_workbook(path: str | Path) -> Problem:
    """Lit un problème ; lève ExcelImportError avec toutes les erreurs trouvées."""
    path = Path(path)
    try:
        workbook = load_workbook(path, read_only=True, data_only=True)
    except (InvalidFileException, zipfile.BadZipFile, KeyError, OSError) as error:
        message = f"« {path.name} » n'est pas un classeur Excel (.xlsx) lisible ({error})"
        raise ExcelImportError([message]) from error
    try:
        return _Reader(workbook, path.stem).problem()
    finally:
        workbook.close()


class _Reader:
    def __init__(self, workbook: Workbook, default_name: str) -> None:
        self.sheets = {_key(ws.title): ws for ws in workbook.worksheets}
        self.default_name = default_name
        self.errors: list[str] = []

    def problem(self) -> Problem:
        missing = [name for name in ("Critères", "Matrice") if _key(name) not in self.sheets]
        if missing:
            found = ", ".join(f"« {ws.title} »" for ws in self.sheets.values())
            raise ExcelImportError(
                [
                    f"Il manque la feuille « {name} » (feuilles trouvées : {found})"
                    for name in missing
                ]
            )
        problem = self._info()
        criteria = self._criteria()
        known = self._alternatives()
        rows = self._matrix(criteria)
        if self.errors:
            raise ExcelImportError(self.errors)
        for criterion in criteria:
            problem.add_criterion(criterion)
        codes = iter(c for c in _codes() if c not in {code for code, _ in known.values()})
        for name, _values in rows:
            code, description = known.get(_key(name)) or (next(codes), "")
            problem.add_alternative(Alternative(code, name, description))
        for alternative, (_name, values) in zip(problem.alternatives, rows, strict=True):
            for criterion, value in zip(criteria, values, strict=True):
                problem.set_value(alternative.id, criterion.id, value)
        return problem

    # ---------- feuilles
    def _info(self) -> Problem:
        values: dict[str, Any] = {}
        sheet = self.sheets.get(_key("Problème"))
        for row in sheet.iter_rows(values_only=True) if sheet else ():
            if row and row[0] is not None:
                values[_key(str(row[0]))] = row[1] if len(row) > 1 else None
        problem = Problem(
            name=_text(values.get("probleme") or values.get("nom")) or self.default_name
        )
        problem.description = _text(values.get("description"))
        problem.decision_maker = _text(values.get("decideur"))
        created = values.get("date")
        if isinstance(created, datetime):  # avant date : datetime en est une sous-classe
            problem.created_at = created.date()
        elif isinstance(created, date):
            problem.created_at = created
        elif created:
            try:
                problem.created_at = datetime.strptime(str(created).strip(), "%d/%m/%Y").date()
            except ValueError:
                self.errors.append(f"Problème, Date : « {created} » attendu au format jj/mm/aaaa")
        kind = _text(values.get("type"))
        if kind:
            match = next((k for label, k in KINDS.items() if _key(label) == _key(kind)), None)
            if match is None:
                choices = ", ".join(KIND_LABELS.values())
                self.errors.append(f"Problème, Type : « {kind} » inconnu ({choices})")
            else:
                problem.kind = match
        return problem

    def _criteria(self) -> list[Criterion]:
        rows = list(_table(self.sheets[_key("Critères")]))
        criteria: list[Criterion] = []
        if rows and "nom" not in rows[0].cells and "critere" not in rows[0].cells:
            self.errors.append("Critères : la colonne « Nom » est obligatoire")
            return criteria
        seen_names: set[str] = set()
        seen_codes: set[str] = set()
        for k, row in enumerate(rows, 1):
            where = f"Critères, ligne {row.number}"
            name = _text(row.cells.get("nom", row.cells.get("critere")))
            if not name:
                self.errors.append(f"{where} : nom vide")
                continue
            code = _text(row.cells.get("code")) or f"C{k}"
            for value, seen, what in ((name, seen_names, "nom"), (code, seen_codes, "code")):
                if _key(value) in seen:
                    self.errors.append(f"{where} : {what} « {value} » en double")
                seen.add(_key(value))
            criteria.append(
                Criterion(
                    id=code,
                    name=name,
                    direction=self._direction(row.cells.get("sens"), where),
                    weight=self._number(row.cells.get("poids"), where, "Poids") or 0.0,
                    unit=_text(row.cells.get("unite")),
                    scale=self._scale(row.cells.get("echelle"), where),
                    preference_type=self._preference(row.cells.get("fonction promethee"), where),
                    q=self._number(row.cells.get("q"), where, "q") or 0.0,
                    p=self._number(row.cells.get("p"), where, "p") or 0.0,
                    s=self._number(row.cells.get("s"), where, "s") or 0.0,
                )
            )
        if not criteria and not self.errors:
            self.errors.append("Critères : aucun critère")
        return criteria

    def _alternatives(self) -> dict[str, tuple[str, str]]:
        """Nom normalisé → (code, description), depuis la feuille facultative « Alternatives »."""
        sheet = self.sheets.get(_key("Alternatives"))
        known: dict[str, tuple[str, str]] = {}
        for row in _table(sheet) if sheet else ():
            name = _text(row.cells.get("nom"))
            code = _text(row.cells.get("code"))
            if name and code:
                known[_key(name)] = (code, _text(row.cells.get("description")))
        return known

    def _matrix(self, criteria: list[Criterion]) -> list[tuple[str, list[float | str | None]]]:
        sheet = self.sheets[_key("Matrice")]
        lines = [(n, row) for n, row in enumerate(sheet.iter_rows(values_only=True), 1)
                 if any(v is not None and str(v).strip() for v in row)]  # fmt: skip
        if not lines:
            self.errors.append("Matrice : feuille vide")
            return []
        _number_row, header = lines[0]
        by_key = {_key(c.name): c for c in criteria} | {_key(c.id): c for c in criteria}
        columns: dict[int, Criterion] = {}
        for j, title in enumerate(header[1:], 1):
            if title is None or not str(title).strip():
                continue
            criterion = by_key.get(_key(str(title)))
            if criterion is None:
                self.errors.append(f"Matrice : colonne « {title} » : critère inconnu")
            else:
                columns[j] = criterion
        for criterion in criteria:
            if criterion not in columns.values():
                self.errors.append(f"Matrice : aucune colonne pour le critère « {criterion.name} »")
        result: list[tuple[str, list[float | str | None]]] = []
        seen: set[str] = set()
        for number, row in lines[1:]:
            name = _text(row[0] if row else None)
            if not name:
                self.errors.append(f"Matrice, ligne {number} : nom d'alternative vide")
                continue
            if _key(name) in seen:
                self.errors.append(f"Matrice, ligne {number} : alternative « {name} » en double")
            seen.add(_key(name))
            values: dict[str, float | str | None] = {}
            for j, criterion in columns.items():
                cell = row[j] if j < len(row) else None
                where = f"Matrice, ligne {number}, colonne {criterion.name}"
                values[criterion.id] = self._value(cell, criterion, where)
            result.append((name, [values.get(c.id) for c in criteria]))
        if not result:
            self.errors.append("Matrice : aucune alternative")
        return result

    # ---------- cellules
    def _number(self, value: Any, where: str, column: str) -> float | None:
        if value is None or isinstance(value, bool):
            return None
        if isinstance(value, int | float):
            return float(value)
        try:
            return parse_number(str(value))
        except ValueError as error:
            self.errors.append(f"{where}, colonne {column} : {error}")
            return None

    def _value(self, value: Any, criterion: Criterion, where: str) -> float | str | None:
        if isinstance(value, str) and criterion.scale and value.strip() in criterion.scale:
            return value.strip()
        if isinstance(value, int | float) and not isinstance(value, bool):
            return float(value)
        if value is None or not str(value).strip():
            return None
        try:
            return parse_number(str(value))
        except ValueError:
            expected = (
                "ni un nombre ni un libellé de l'échelle" if criterion.scale else "pas un nombre"
            )
            self.errors.append(f"{where} : « {value} » n'est {expected}")
            return None

    def _direction(self, value: Any, where: str) -> Direction:
        text = _key(_text(value))
        for direction, words in DIRECTIONS.items():
            if text in words:
                return direction
        self.errors.append(f"{where}, colonne Sens : « {_text(value)} » (attendu max ou min)")
        return Direction.MAX

    def _scale(self, value: Any, where: str) -> dict[str, float] | None:
        text = _text(value)
        if not text:
            return None
        scale: dict[str, float] = {}
        for part in text.split(";"):
            label, _sep, score = part.partition("=")
            try:
                number = parse_number(score)
            except ValueError:
                number = None
            if not label.strip() or number is None:
                self.errors.append(
                    f"{where}, colonne Échelle : « {part.strip()} » (attendu Libellé=note)"
                )
                continue
            scale[label.strip()] = number
        return scale or None

    def _preference(self, value: Any, where: str) -> int:
        number = self._number(value, where, "Fonction PROMETHEE")
        if number is None:
            return 1
        if number not in {1, 2, 3, 4, 5, 6}:
            self.errors.append(f"{where}, colonne Fonction PROMETHEE : {value} (attendu 1 à 6)")
            return 1
        return int(number)


def write_template(path: str | Path) -> Path:
    """Classeur prêt à remplir : un petit exemple et une feuille « Mode d'emploi »."""
    example = Problem(name="Mon problème", description="Remplacez cet exemple par vos données.")
    for code, name, description in (("A", "Option A", ""), ("B", "Option B", ""),
                                    ("C", "Option C", "")):  # fmt: skip
        example.add_alternative(Alternative(code, name, description))
    for new in (
        Criterion("C1", "Prix", Direction.MIN, 0.4, "DA"),
        Criterion("C2", "Qualité", Direction.MAX, 0.35, "/10"),
        Criterion("C3", "Service", Direction.MAX, 0.25, scale={"Faible": 1, "Moyen": 2, "Bon": 3}),
    ):
        example.add_criterion(new)
    rows: dict[str, tuple[float | str, ...]] = {
        "A": (4200, 7, "Bon"), "B": (3900, 6, "Moyen"), "C": (4500, 9, "Faible")
    }  # fmt: skip
    for code, values in rows.items():
        for column, value in zip(("C1", "C2", "C3"), values, strict=True):
            example.set_value(code, column, value)
    target = export_workbook(path, ReportData(example))
    workbook = load_workbook(target)
    guide = workbook.create_sheet("Mode d'emploi", 0)
    for line in GUIDE:
        guide.append([line])
    guide.column_dimensions["A"].width = 110
    guide["A1"].font = Font(bold=True, size=13)
    workbook.active = 0
    workbook.save(target)
    return target


GUIDE = (
    "DeciCore : modèle d'import d'un problème",
    "",
    "1. Feuille « Critères » : une ligne par critère. Nom et Sens (max ou min) sont obligatoires.",
    "   Poids : de préférence de somme 1 (DeciCore peut les normaliser). Unité : facultative.",
    "   Échelle (critère qualitatif) : Libellé=note séparés par « ; », ex. Faible=1; Bon=3.",
    "   Fonction PROMETHEE (1 à 6) et seuils q, p, s : facultatifs (1 = usuelle par défaut).",
    "2. Feuille « Matrice » : une ligne par alternative, son nom en première colonne ;",
    "   une colonne par critère, titrée par le nom (ou le code) du critère.",
    "   Nombres : 4200, 4 200 ou 8,5 acceptés ; cellule vide = valeur à compléter ensuite.",
    "3. Feuille « Alternatives » (facultative) : code et description de chaque alternative.",
    "4. Feuille « Problème » (facultative) : nom, décideur, date (jj/mm/aaaa), description, type",
    "   (Multicritère, Incertitude ou Risque ; pour le risque, les poids sont les probabilités).",
    "",
    "Puis dans DeciCore : Fichier → Importer depuis Excel… Toutes les erreurs sont signalées",
    "ensemble, avec la feuille, la ligne et la colonne concernées.",
)


# ---------- outils
def _table(sheet: Worksheet) -> Iterator[_Row]:
    """Lignes non vides d'une feuille à en-tête ; colonnes indexées par en-tête normalisé."""
    header: list[str] | None = None
    for number, row in enumerate(sheet.iter_rows(values_only=True), 1):
        if not any(v is not None and str(v).strip() for v in row):
            continue
        if header is None:
            header = [_key(str(v)) if v is not None else "" for v in row]
            continue
        yield _Row(number, {h: v for h, v in zip(header, row, strict=False) if h})


def _key(text: str) -> str:
    """Comparaison souple : sans accents, sans casse, espaces réduits."""
    stripped = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in stripped if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())


def _text(value: Any) -> str:
    return "" if value is None else str(value).strip()


def _codes() -> Iterator[str]:
    letters = string.ascii_uppercase
    yield from letters
    yield from (a + b for a in letters for b in letters)
