"""Import d'un problème depuis un fichier CSV (EF-06).

Format (séparateur « ; », « , » ou tabulation, détecté automatiquement ; virgule décimale
acceptée avec le séparateur « ; ») ::

    Alternative;Prix;Qualité;Délai
    #sens;min;max;min
    #poids;0,4;0,35;0,25
    #unité;DA;/5;jours
    Fournisseur A;1200;4;10
    Fournisseur B;1100;3;14

- 1re ligne : en-tête ; la 1re cellule nomme la colonne des alternatives, les suivantes sont les
  noms des critères ;
- lignes facultatives commençant par ``#sens`` (max/min), ``#poids`` et ``#unité`` ;
- autres lignes : une alternative (nom puis ses performances) ; cellule vide = valeur manquante,
  signalée ensuite par la validation (V-03).

Sans ligne ``#sens``, tous les critères sont à maximiser ; sans ``#poids``, les poids sont égaux.
Toutes les erreurs sont rapportées ensemble (``DataImportError``) avec la ligne et la colonne.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from mcda_core.formatting import parse_number
from mcda_core.io.excel_import import DIRECTIONS
from mcda_core.io.json_io import DataImportError
from mcda_core.model import Alternative, Criterion, Direction, Problem

META = {"sens": "direction", "direction": "direction", "poids": "weight", "weight": "weight",
        "unité": "unit", "unite": "unit", "unit": "unit"}  # fmt: skip


def read_csv(path: str | Path, name: str | None = None) -> Problem:
    source = Path(path)
    try:
        text = source.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError:
        text = source.read_text(encoding="cp1252")
    except OSError as error:
        raise DataImportError([f"Lecture impossible de {source.name} : {error}"]) from error
    return parse_csv(text, name or source.stem)


def _delimiter(text: str) -> str:
    """Séparateur le plus fréquent de l'en-tête (« ; » prioritaire en cas d'égalité)."""
    header = next((line for line in text.splitlines() if line.strip()), "")
    counts = {d: header.count(d) for d in (";", "\t", ",")}
    best = max(counts, key=lambda d: counts[d])
    return best if counts[best] else ","


def parse_csv(text: str, name: str = "Problème importé") -> Problem:
    """Construit un problème à partir du texte CSV ; toutes les erreurs sont levées ensemble."""
    reader = csv.reader(io.StringIO(text), delimiter=_delimiter(text))
    rows = [r for r in reader if any(c.strip() for c in r)]
    if len(rows) < 2:  # noqa: PLR2004
        raise DataImportError(["Le fichier doit contenir un en-tête et au moins une alternative"])
    names = [c.strip() for c in rows[0]][1:]
    if not names:
        raise DataImportError(["L'en-tête doit nommer au moins un critère après la 1re colonne"])
    errors: list[str] = []
    meta, data = _split_rows(rows[1:], errors)
    problem = Problem(name=name)
    columns = _add_criteria(problem, names, meta, errors)
    _add_alternatives(problem, data, columns, len(names), errors)
    if errors:
        raise DataImportError(errors)
    return problem


def _split_rows(
    rows: list[list[str]], errors: list[str]
) -> tuple[dict[str, list[str]], list[tuple[int, list[str]]]]:
    """Sépare les lignes spéciales (#sens, #poids, #unité) des lignes d'alternatives."""
    meta: dict[str, list[str]] = {}
    data: list[tuple[int, list[str]]] = []
    for number, row in enumerate(rows, start=2):
        first = row[0].strip()
        if not first.startswith("#"):
            data.append((number, row))
            continue
        key = META.get(first[1:].strip().casefold())
        if key is None:
            errors.append(f"Ligne {number} : ligne spéciale inconnue « {first} »")
        else:
            meta[key] = [c.strip() for c in row[1:]]
    return meta, data


def _add_criteria(
    problem: Problem, names: list[str], meta: dict[str, list[str]], errors: list[str]
) -> dict[str, int]:
    """Crée les critères ; renvoie, pour chaque critère créé, sa colonne dans le fichier."""
    columns: dict[str, int] = {}
    for j, criterion_name in enumerate(names):
        column = j + 2
        direction = Direction.MAX
        raw = _meta(meta, "direction", j)
        if raw:
            found = [d for d, words in DIRECTIONS.items() if raw.casefold() in words]
            if found:
                direction = found[0]
            else:
                errors.append(f"#sens, colonne {column} : « {raw} » n'est ni max ni min")
        weight = 1.0 / len(names)
        raw = _meta(meta, "weight", j)
        if raw:
            try:
                weight = parse_number(raw) or 0.0
            except ValueError as error:
                errors.append(f"#poids, colonne {column} : {error}")
        code = f"C{j + 1}"
        try:
            problem.add_criterion(
                Criterion(code, criterion_name, direction, weight, _meta(meta, "unit", j))
            )
        except ValueError as error:
            errors.append(f"En-tête, colonne {column} : {error}")
            continue
        columns[code] = j + 1
    return columns


def _add_alternatives(
    problem: Problem,
    data: list[tuple[int, list[str]]],
    columns: dict[str, int],
    width: int,
    errors: list[str],
) -> None:
    for k, (number, row) in enumerate(data, start=1):
        alt_name = row[0].strip()
        try:
            problem.add_alternative(Alternative(f"A{k}", alt_name))
        except ValueError as error:
            errors.append(f"Ligne {number} : {error}")
            continue
        if any(c.strip() for c in row[width + 1 :]):
            errors.append(f"Ligne {number} : plus de valeurs que de critères")
        for criterion in problem.criteria:
            index = columns[criterion.id]
            raw = row[index].strip() if index < len(row) else ""
            try:
                value = parse_number(raw)
            except ValueError as error:
                errors.append(f"Ligne {number}, colonne {index + 1} ({alt_name} / "
                              f"{criterion.name}) : {error}")  # fmt: skip
                continue
            if value is not None:
                problem.set_value(f"A{k}", criterion.id, value)


def _meta(meta: dict[str, list[str]], key: str, j: int) -> str:
    values = meta.get(key, [])
    return values[j] if j < len(values) else ""


def write_csv_template(path: str | Path) -> Path:
    """Modèle CSV commenté, prêt à remplir dans un tableur."""
    target = Path(path)
    target.write_text(
        "Alternative;Prix;Qualité;Délai\n"
        "#sens;min;max;min\n"
        "#poids;0,4;0,35;0,25\n"
        "#unité;DA;/5;jours\n"
        "Fournisseur A;1200;4;10\n"
        "Fournisseur B;1100;3;14\n"
        "Fournisseur C;1350;5;7\n",
        encoding="utf-8-sig",
    )
    return target
