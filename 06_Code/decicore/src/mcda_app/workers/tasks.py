"""Calculs longs hors du fil de l'interface (ENF-06) : Monte-Carlo, balayages, recommandation.

``run_in_background`` exécute une fonction pure du cœur dans le pool de threads de Qt et renvoie
son résultat (ou son erreur) au fil de l'interface par des signaux en file d'attente : la fenêtre
reste réactive et aucun widget n'est touché depuis le thread de travail.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal


class _Signals(QObject):
    finished = Signal(object)
    failed = Signal(object)


class Task(QRunnable):
    """Unité de travail : appelle ``function`` et émet ``finished`` ou ``failed``."""

    def __init__(self, function: Callable[[], Any]) -> None:
        super().__init__()
        self.function = function
        self.signals = _Signals()
        self.setAutoDelete(False)  # l'appelant garde la référence jusqu'au signal

    def run(self) -> None:
        try:
            result = self.function()
        except Exception as error:  # noqa: BLE001 — toute erreur revient à l'interface
            self.signals.failed.emit(error)
        else:
            self.signals.finished.emit(result)


_RUNNING: set[Task] = set()  # empêche le ramasse-miettes de détruire une tâche en cours


def run_in_background(
    function: Callable[[], Any],
    on_done: Callable[[Any], None],
    on_error: Callable[[Exception], None],
) -> Task:
    """Lance ``function`` dans un thread de travail ; les rappels s'exécutent dans l'interface."""
    task = Task(function)

    def finished(result: Any) -> None:
        _RUNNING.discard(task)
        on_done(result)

    def failed(error: Exception) -> None:
        _RUNNING.discard(task)
        on_error(error)

    task.signals.finished.connect(finished)
    task.signals.failed.connect(failed)
    _RUNNING.add(task)
    QThreadPool.globalInstance().start(task)
    return task


def wait_for_tasks(timeout_ms: int = 30_000) -> bool:
    """Attend la fin des tâches puis livre leurs signaux (tests, fermeture de l'application)."""
    from PySide6.QtCore import QCoreApplication  # noqa: PLC0415

    done = QThreadPool.globalInstance().waitForDone(timeout_ms)
    QCoreApplication.processEvents()
    return bool(done)


def busy() -> bool:
    """Vrai tant qu'une tâche n'a pas rendu son résultat."""
    return bool(_RUNNING)
