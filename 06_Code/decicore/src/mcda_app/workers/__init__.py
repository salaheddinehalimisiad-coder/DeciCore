"""Exécution des calculs longs dans un thread de travail."""

from mcda_app.workers.tasks import Task, busy, run_in_background, wait_for_tasks

__all__ = ["Task", "busy", "run_in_background", "wait_for_tasks"]
