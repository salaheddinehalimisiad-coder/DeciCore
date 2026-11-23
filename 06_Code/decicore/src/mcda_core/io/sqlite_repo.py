"""Persistance SQLite via SQLAlchemy 2 (ADR-06, S1-6).

Tables du MCD du dossier de conception : problème, alternatives, critères (avec leurs
paramètres PROMETHEE), évaluations, exécutions de méthodes et scores, plus les réglages des
méthodes (``problem_settings``, JSON versionné). Réenregistrer un problème le met à jour sur
place : l'historique de ses exécutions est conservé.

Les tables manquantes sont créées à l'ouverture : une base d'une version précédente reste
lisible sans migration.
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path
from typing import Any

from sqlalchemy import (
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    create_engine,
    delete,
    event,
    select,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from mcda_core.io.settings import SETTINGS_VERSION, ProblemSettings
from mcda_core.methods import MethodResult
from mcda_core.model import Alternative, Criterion, Direction, Problem, ProblemKind


class Base(DeclarativeBase):
    pass


@dataclass(frozen=True)
class ProblemSummary:
    """Fiche d'un problème enregistré, sans charger sa matrice."""

    id: str
    name: str
    kind: str
    alternatives: int
    criteria: int
    created_at: date
    runs: int


class ProblemRow(Base):
    __tablename__ = "problem"
    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    decision_maker: Mapped[str] = mapped_column(String(200), default="")
    created_at: Mapped[date] = mapped_column(Date)
    kind: Mapped[str] = mapped_column(String(20))
    alternatives: Mapped[list[AlternativeRow]] = relationship(
        cascade="all, delete-orphan", order_by="AlternativeRow.position"
    )
    criteria: Mapped[list[CriterionRow]] = relationship(
        cascade="all, delete-orphan", order_by="CriterionRow.position"
    )
    runs: Mapped[list[RunRow]] = relationship(cascade="all, delete-orphan")


class AlternativeRow(Base):
    __tablename__ = "alternative"
    pk: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(ForeignKey("problem.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(50))
    name: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text, default="")
    position: Mapped[int] = mapped_column(Integer)


class CriterionRow(Base):
    __tablename__ = "criterion"
    pk: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(ForeignKey("problem.id", ondelete="CASCADE"))
    code: Mapped[str] = mapped_column(String(50))
    name: Mapped[str] = mapped_column(String(200))
    unit: Mapped[str] = mapped_column(String(50), default="")
    direction: Mapped[str] = mapped_column(String(3))
    weight: Mapped[float] = mapped_column(Float)
    scale_json: Mapped[str | None] = mapped_column(Text, nullable=True)
    pref_type: Mapped[int] = mapped_column(Integer, default=1)
    q: Mapped[float] = mapped_column(Float, default=0.0)
    p: Mapped[float] = mapped_column(Float, default=0.0)
    s: Mapped[float] = mapped_column(Float, default=0.0)
    position: Mapped[int] = mapped_column(Integer)


class EvaluationRow(Base):
    __tablename__ = "evaluation"
    problem_id: Mapped[str] = mapped_column(
        ForeignKey("problem.id", ondelete="CASCADE"), primary_key=True
    )
    alternative_code: Mapped[str] = mapped_column(String(50), primary_key=True)
    criterion_code: Mapped[str] = mapped_column(String(50), primary_key=True)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)


class SettingsRow(Base):
    __tablename__ = "problem_settings"
    problem_id: Mapped[str] = mapped_column(
        ForeignKey("problem.id", ondelete="CASCADE"), primary_key=True
    )
    version: Mapped[int] = mapped_column(Integer)
    data: Mapped[str] = mapped_column(Text)


class RunRow(Base):
    __tablename__ = "run"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    problem_id: Mapped[str] = mapped_column(ForeignKey("problem.id", ondelete="CASCADE"))
    method: Mapped[str] = mapped_column(String(50))
    params_json: Mapped[str] = mapped_column(Text)
    weights_json: Mapped[str] = mapped_column(Text)
    computed_at: Mapped[datetime] = mapped_column(DateTime)
    scores: Mapped[list[RunScoreRow]] = relationship(cascade="all, delete-orphan")


class RunScoreRow(Base):
    __tablename__ = "run_score"
    run_id: Mapped[int] = mapped_column(ForeignKey("run.id", ondelete="CASCADE"), primary_key=True)
    alternative_code: Mapped[str] = mapped_column(String(50), primary_key=True)
    score: Mapped[float] = mapped_column(Float)
    rank: Mapped[int] = mapped_column(Integer)


def _enable_foreign_keys(dbapi_connection: Any, _record: Any) -> None:
    """SQLite n'applique les clés étrangères (et donc les cascades) que si on le demande."""
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


class SqliteRepository:
    """Enregistre et relit des problèmes dans une base SQLite (un seul fichier)."""

    def __init__(self, path: str | Path = "decicore.db") -> None:
        url = "sqlite://" if str(path) == ":memory:" else f"sqlite:///{Path(path)}"
        self.engine = create_engine(url)
        event.listen(self.engine, "connect", _enable_foreign_keys)
        Base.metadata.create_all(self.engine)

    def close(self) -> None:
        """Ferme les connexions ouvertes (à appeler en quittant l'application)."""
        self.engine.dispose()

    def exists(self, problem_id: str) -> bool:
        with Session(self.engine) as session:
            return session.get(ProblemRow, problem_id) is not None

    def save(self, problem: Problem, settings: ProblemSettings | None = None) -> None:
        """Enregistre le problème ; sans ``settings``, les réglages déjà en base sont gardés."""
        with Session(self.engine) as session, session.begin():
            session.execute(delete(EvaluationRow).where(EvaluationRow.problem_id == problem.id))
            row = session.get(ProblemRow, problem.id)
            if row is None:
                row = ProblemRow(id=problem.id)
                session.add(row)
            self._fill_row(row, problem)  # mise à jour sur place : les exécutions sont gardées
            session.flush()  # le problème doit exister avant ses évaluations (clé étrangère)
            matrix = problem.matrix
            for i, alt in enumerate(problem.alternatives):
                for j, crit in enumerate(problem.criteria):
                    value = float(matrix[i, j])
                    session.add(
                        EvaluationRow(
                            problem_id=problem.id,
                            alternative_code=alt.id,
                            criterion_code=crit.id,
                            value=None if math.isnan(value) else value,
                        )
                    )
            if settings is not None:
                session.merge(
                    SettingsRow(
                        problem_id=problem.id, version=SETTINGS_VERSION, data=settings.to_json()
                    )
                )

    def load_settings(self, problem_id: str) -> ProblemSettings:
        """Réglages du problème ; valeurs par défaut s'il a été enregistré sans réglages."""
        with Session(self.engine) as session:
            if session.get(ProblemRow, problem_id) is None:
                raise KeyError(problem_id)
            row = session.get(SettingsRow, problem_id)
            return ProblemSettings() if row is None else ProblemSettings.from_json(row.data)

    def load(self, problem_id: str) -> Problem:
        with Session(self.engine) as session:
            row = session.get(ProblemRow, problem_id)
            if row is None:
                raise KeyError(problem_id)
            problem = Problem(
                id=row.id,
                name=row.name,
                description=row.description,
                decision_maker=row.decision_maker,
                created_at=row.created_at,
                kind=ProblemKind(row.kind),
            )
            for a in row.alternatives:
                problem.add_alternative(Alternative(a.code, a.name, a.description))
            for c in row.criteria:
                problem.add_criterion(
                    Criterion(
                        id=c.code,
                        name=c.name,
                        direction=Direction(c.direction),
                        weight=c.weight,
                        unit=c.unit,
                        scale=json.loads(c.scale_json) if c.scale_json else None,
                        preference_type=c.pref_type,
                        q=c.q,
                        p=c.p,
                        s=c.s,
                    )
                )
            evaluations = session.scalars(
                select(EvaluationRow).where(EvaluationRow.problem_id == problem_id)
            )
            for e in evaluations:
                problem.set_value(e.alternative_code, e.criterion_code, e.value)
            return problem

    def list_problems(self) -> list[tuple[str, str]]:
        with Session(self.engine) as session:
            return [(r.id, r.name) for r in session.scalars(select(ProblemRow))]

    def summaries(self) -> list[ProblemSummary]:
        """Problèmes enregistrés, du plus récent au plus ancien (écran d'accueil, explorateur)."""
        with Session(self.engine) as session:
            out = [
                ProblemSummary(
                    r.id,
                    r.name,
                    r.kind,
                    len(r.alternatives),
                    len(r.criteria),
                    r.created_at,
                    len(r.runs),
                )
                for r in session.scalars(select(ProblemRow))
            ]
        return sorted(out, key=lambda s: (s.created_at, s.name), reverse=True)

    def delete(self, problem_id: str) -> None:
        with Session(self.engine) as session, session.begin():
            row = session.get(ProblemRow, problem_id)
            if row is not None:
                session.delete(row)

    def save_run(self, problem: Problem, result: MethodResult) -> int:
        with Session(self.engine) as session, session.begin():
            run = RunRow(
                problem_id=problem.id,
                method=result.method,
                params_json=json.dumps(result.params, default=str),
                weights_json=json.dumps(problem.weights.tolist()),
                computed_at=result.computed_at,
            )
            run.scores = [
                RunScoreRow(alternative_code=a, score=float(s), rank=r)
                for a, s, r in zip(result.alternative_ids, result.scores, result.ranks, strict=True)
            ]
            session.add(run)
            session.flush()
            return run.id

    def runs(self, problem_id: str) -> list[tuple[int, str, datetime]]:
        with Session(self.engine) as session:
            rows = session.scalars(select(RunRow).where(RunRow.problem_id == problem_id))
            return [(r.id, r.method, r.computed_at) for r in rows]

    @staticmethod
    def _fill_row(row: ProblemRow, problem: Problem) -> None:
        row.name = problem.name
        row.description = problem.description
        row.decision_maker = problem.decision_maker
        row.created_at = problem.created_at
        row.kind = problem.kind.value
        row.alternatives = [
            AlternativeRow(code=a.id, name=a.name, description=a.description, position=i)
            for i, a in enumerate(problem.alternatives)
        ]
        row.criteria = [
            CriterionRow(
                code=c.id,
                name=c.name,
                unit=c.unit,
                direction=c.direction.value,
                weight=c.weight,
                scale_json=json.dumps(c.scale) if c.scale else None,
                pref_type=c.preference_type,
                q=c.q,
                p=c.p,
                s=c.s,
                position=i,
            )
            for i, c in enumerate(problem.criteria)
        ]
