"""Échange d'un problème complet au format JSON, et export JSON des résultats (EF-06, EF-23).

Format d'un problème (``"format": "decicore-problem"``, ``"version": 1``) ::

    {
      "format": "decicore-problem", "version": 1,
      "problem": {"name": …, "description": …, "decision_maker": …, "created_at": "2026-11-22",
                  "kind": "MULTICRITERIA" | "UNCERTAINTY" | "RISK"},
      "alternatives": [{"id": "A", "name": …, "description": …}, …],
      "criteria": [{"id": "C1", "name": …, "direction": "MAX" | "MIN", "weight": 0.3,
                    "unit": …, "scale": {"Faible": 1, …} | null,
                    "preference_type": 1, "q": 0, "p": 0, "s": 0}, …],
      "matrix": [[…], …],            // une ligne par alternative, null = valeur manquante
      "settings": {…} | null         // réglages des méthodes (facultatif)
    }

Seuls ``name``, ``alternatives``, ``criteria`` et ``matrix`` sont obligatoires ; toutes les
erreurs sont rapportées ensemble (``DataImportError``) sans rien créer.

L'export des résultats (``results_to_dict``) consigne pour chaque méthode ses paramètres, les
poids utilisés et la date du calcul (traçabilité, ENF-10).
"""

from __future__ import annotations

import json
import math
from collections.abc import Mapping
from dataclasses import fields, is_dataclass
from datetime import date, datetime
from enum import Enum
from pathlib import Path
from typing import Any

import numpy as np

from mcda_core.io.settings import ProblemSettings
from mcda_core.model import Alternative, Criterion, Direction, Problem, ProblemKind
from mcda_core.recommendation.report import ReportData

FORMAT = "decicore-problem"
RESULTS_FORMAT = "decicore-results"
VERSION = 1


class DataImportError(ValueError):
    """Fichier illisible ou incohérent ; ``errors`` liste chaque problème trouvé."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        super().__init__("Import impossible :\n" + "\n".join(f"• {e}" for e in errors))


# ---------------------------------------------------------------- conversion générique
def to_plain(value: Any) -> Any:  # noqa: PLR0911 — un cas par type
    """Convertit récursivement en types JSON (NaN → null, tableaux NumPy → listes)."""
    if value is None or isinstance(value, bool | str | int):
        return value
    if isinstance(value, float):
        return None if math.isnan(value) or math.isinf(value) else value
    if isinstance(value, np.generic):
        return to_plain(value.item())
    if isinstance(value, np.ndarray):
        return [to_plain(v) for v in value.tolist()]
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, datetime | date):
        return value.isoformat()
    if isinstance(value, Path):
        return str(value)
    if is_dataclass(value) and not isinstance(value, type):
        return {f.name: to_plain(getattr(value, f.name)) for f in fields(value)}
    if isinstance(value, Mapping):
        return {str(k): to_plain(v) for k, v in value.items()}
    if isinstance(value, list | tuple | set | frozenset):
        return [to_plain(v) for v in value]
    if hasattr(value, "to_dict"):
        return to_plain(value.to_dict())
    return str(value)


# ---------------------------------------------------------------- problème → JSON
def problem_to_dict(problem: Problem, settings: ProblemSettings | None = None) -> dict[str, Any]:
    """Problème en types JSON purs (échelles lues d'Excel : entiers NumPy possibles)."""
    data: dict[str, Any] = to_plain(_problem_fields(problem))
    data["settings"] = None if settings is None else json.loads(settings.to_json())
    return data


def _problem_fields(problem: Problem) -> dict[str, Any]:
    return {
        "format": FORMAT,
        "version": VERSION,
        "problem": {
            "name": problem.name,
            "description": problem.description,
            "decision_maker": problem.decision_maker,
            "created_at": problem.created_at.isoformat(),
            "kind": problem.kind.value,
        },
        "alternatives": [
            {"id": a.id, "name": a.name, "description": a.description} for a in problem.alternatives
        ],
        "criteria": [
            {
                "id": c.id,
                "name": c.name,
                "direction": c.direction.value,
                "weight": c.weight,
                "unit": c.unit,
                "scale": c.scale,
                "preference_type": c.preference_type,
                "q": c.q,
                "p": c.p,
                "s": c.s,
            }
            for c in problem.criteria
        ],
        "matrix": problem.matrix,
    }


def save_problem_json(
    path: str | Path, problem: Problem, settings: ProblemSettings | None = None
) -> Path:
    target = Path(path)
    target.write_text(
        json.dumps(problem_to_dict(problem, settings), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return target


# ---------------------------------------------------------------- JSON → problème
def problem_from_dict(data: Any) -> tuple[Problem, ProblemSettings | None]:
    """Reconstruit un problème ; lève DataImportError avec toutes les erreurs trouvées."""
    errors: list[str] = []
    if not isinstance(data, dict):
        raise DataImportError(["Le fichier ne contient pas un objet JSON"])
    if data.get("format", FORMAT) != FORMAT:
        raise DataImportError([f"Format inconnu : « {data.get('format')} » (attendu : {FORMAT})"])
    if int(data.get("version", VERSION)) > VERSION:
        raise DataImportError(["Fichier écrit par une version plus récente de DeciCore"])
    problem = _problem_header(data.get("problem", data), errors)
    for k, raw in enumerate(_list(data, "alternatives", errors)):
        _add(errors, f"Alternative n° {k + 1}", lambda r=raw: problem.add_alternative(_alt(r)))
    for k, raw in enumerate(_list(data, "criteria", errors)):
        _add(errors, f"Critère n° {k + 1}", lambda r=raw: problem.add_criterion(_crit(r)))
    _fill_matrix(problem, data.get("matrix"), errors)
    settings = None
    if data.get("settings"):
        try:
            settings = ProblemSettings.from_json(json.dumps(data["settings"]))
        except (ValueError, TypeError, KeyError) as error:
            errors.append(f"Réglages illisibles : {error}")
    if errors:
        raise DataImportError(errors)
    return problem, settings


def load_problem_json(path: str | Path) -> tuple[Problem, ProblemSettings | None]:
    source = Path(path)
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError) as error:
        raise DataImportError([f"Lecture impossible de {source.name} : {error}"]) from error
    except json.JSONDecodeError as error:
        raise DataImportError(
            [f"JSON invalide (ligne {error.lineno}, colonne {error.colno}) : {error.msg}"]
        ) from error
    return problem_from_dict(data)


def _problem_header(raw: Any, errors: list[str]) -> Problem:
    if not isinstance(raw, dict):
        errors.append("La rubrique « problem » doit être un objet")
        raw = {}
    name = str(raw.get("name") or "").strip()
    if not name:
        errors.append("Le nom du problème est obligatoire")
    problem = Problem(name=name or "Problème importé")
    problem.description = str(raw.get("description") or "")
    problem.decision_maker = str(raw.get("decision_maker") or "")
    if raw.get("created_at"):
        try:
            problem.created_at = date.fromisoformat(str(raw["created_at"])[:10])
        except ValueError:
            errors.append(f"Date invalide : « {raw['created_at']} » (attendu AAAA-MM-JJ)")
    if raw.get("kind"):
        try:
            problem.kind = ProblemKind(str(raw["kind"]).upper())
        except ValueError:
            errors.append(f"Type de problème inconnu : « {raw['kind']} »")
    return problem


def _list(data: dict[str, Any], key: str, errors: list[str]) -> list[Any]:
    value = data.get(key)
    if not isinstance(value, list):
        errors.append(f"La rubrique « {key} » (liste) est obligatoire")
        return []
    return value


def _add(errors: list[str], where: str, action: Any) -> None:
    try:
        action()
    except (ValueError, TypeError, KeyError, AttributeError) as error:
        errors.append(f"{where} : {error}")


def _alt(raw: Any) -> Alternative:
    if not isinstance(raw, dict):
        raise TypeError("objet attendu")
    name = str(raw.get("name") or "").strip()
    return Alternative(str(raw.get("id") or name), name, str(raw.get("description") or ""))


def _crit(raw: Any) -> Criterion:
    if not isinstance(raw, dict):
        raise TypeError("objet attendu")
    name = str(raw.get("name") or "").strip()
    direction = str(raw.get("direction") or "MAX").upper()
    if direction not in Direction.__members__:
        raise ValueError(f"sens « {raw.get('direction')} » inconnu (MAX ou MIN)")
    scale = raw.get("scale")
    if scale is not None and not isinstance(scale, dict):
        raise TypeError("l'échelle doit être un objet {libellé: note}")
    preference = int(raw.get("preference_type", 1))
    if not 1 <= preference <= 6:  # noqa: PLR2004
        raise ValueError("la fonction de préférence PROMETHEE doit être entre 1 et 6")
    return Criterion(
        id=str(raw.get("id") or name),
        name=name,
        direction=Direction(direction),
        weight=float(raw.get("weight", 0.0)),
        unit=str(raw.get("unit") or ""),
        scale={str(k): float(v) for k, v in scale.items()} if scale else None,
        preference_type=preference,
        q=float(raw.get("q", 0.0)),
        p=float(raw.get("p", 0.0)),
        s=float(raw.get("s", 0.0)),
    )


def _fill_matrix(problem: Problem, rows: Any, errors: list[str]) -> None:
    m, n = len(problem.alternatives), len(problem.criteria)
    if rows is None:
        errors.append("La rubrique « matrix » (liste de lignes) est obligatoire")
        return
    if not isinstance(rows, list) or len(rows) != m:
        errors.append(f"La matrice doit avoir {m} ligne(s), une par alternative")
        return
    for alternative, row in zip(problem.alternatives, rows, strict=True):
        if not isinstance(row, list) or len(row) != n:
            errors.append(f"La ligne de {alternative.name} doit avoir {n} valeur(s)")
            continue
        for criterion, value in zip(problem.criteria, row, strict=True):
            where = f"{alternative.name} / {criterion.name}"
            if value is None or isinstance(value, bool):
                if isinstance(value, bool):
                    errors.append(f"{where} : valeur booléenne refusée")
                continue
            try:
                problem.set_value(alternative.id, criterion.id, value)
            except (ValueError, TypeError) as error:
                errors.append(f"{where} : {error}")


# ---------------------------------------------------------------- résultats → JSON
def results_to_dict(data: ReportData) -> dict[str, Any]:
    """Résultats complets et traçables : problème, méthodes, agrégation, recommandation."""
    problem = data.problem
    weights = to_plain(problem.weights)
    out: dict[str, Any] = {
        "format": RESULTS_FORMAT,
        "version": VERSION,
        "generated": data.generated.isoformat(),
        "problem": problem_to_dict(problem),
        "methods": [
            {
                "method": r.method,
                "computed_at": r.computed_at.isoformat(timespec="seconds"),
                "params": to_plain(r.params),
                "weights": weights,
                "alternatives": [
                    {"id": a, "score": to_plain(s), "rank": k}
                    for a, s, k in zip(r.alternative_ids, r.scores, r.ranks, strict=True)
                ],
                "order": r.order,
            }
            for r in data.results
        ],
        "aggregation": None,
        "recommendation": None,
        "uncertainty": to_plain(data.uncertainty),
        "tree": None if data.tree is None else to_plain(data.tree.to_dict()),
    }
    cons = data.consensus
    if cons is not None:
        out["aggregation"] = {
            "methods": list(cons.methods),
            "alternatives": [
                {
                    "id": a,
                    "ranks": dict(zip(cons.methods, to_plain(cons.ranks[i]), strict=True)),
                    "mean_rank": to_plain(cons.mean_rank[i]),
                    "borda": to_plain(cons.borda[i]),
                    "copeland": to_plain(cons.copeland[i]),
                    "first_rank_votes": to_plain(cons.first_votes[i]),
                    "final_rank": cons.final_ranks[i],
                }
                for i, a in enumerate(cons.alternative_ids)
            ],
            "order": cons.order,
            "consensus_level": cons.consensus_level,
            "kendall": to_plain(cons.agreement),
            "spearman": to_plain(cons.spearman),
        }
    rec = data.recommendation
    if rec is not None:
        out["recommendation"] = {
            "winner": rec.winner,
            "winner_name": rec.winner_name,
            "runner_up": rec.runner_up,
            "robustness": rec.robustness,
            "level": rec.level,
            "summary": rec.summary,
            "reserves": list(rec.reserves),
        }
    plain: dict[str, Any] = to_plain(out)  # rangs agrégés, scores : entiers et réels NumPy
    return plain


def export_results_json(path: str | Path, data: ReportData) -> Path:
    target = Path(path)
    target.write_text(
        json.dumps(results_to_dict(data), ensure_ascii=False, indent=2), encoding="utf-8"
    )
    return target
