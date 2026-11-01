"""Annuler / rétablir (S4-8) par instantanés.

Avant et après chaque modification, le contrôleur fige le problème et ses réglages
(``memento``). Annuler restaure l'instantané d'avant, rétablir celui d'après. Une seule
mécanique couvre toutes les modifications : aucune opération inverse à écrire (ni à oublier).
Un problème pèse quelques kilo-octets, la mémoire n'est pas un sujet.
"""

from __future__ import annotations

import functools
from collections.abc import Callable
from typing import TYPE_CHECKING, Any, TypeVar, cast

from PySide6.QtGui import QUndoCommand

if TYPE_CHECKING:
    from mcda_app.controllers.project import ProjectController

F = TypeVar("F", bound=Callable[..., Any])
Label = str | Callable[..., str]
MergeKey = Callable[..., str | None]


class SnapshotCommand(QUndoCommand):
    """Une étape de l'historique : l'état avant et l'état après."""

    def __init__(
        self,
        controller: ProjectController,
        text: str,
        before: bytes,
        after: bytes,
        merge_key: str | None,
    ) -> None:
        super().__init__(text)
        self.controller, self.before, self.after = controller, before, after
        self.merge_key = merge_key
        self._pushed = False  # push() appelle redo() : l'état « après » est déjà en place

    def id(self) -> int:
        return -1 if self.merge_key is None else 1 + hash(self.merge_key) % 1_000_000

    def mergeWith(self, other: QUndoCommand) -> bool:  # noqa: N802 - nom imposé par Qt
        """Frappes successives dans un même champ : une seule étape."""
        if not isinstance(other, SnapshotCommand) or other.merge_key != self.merge_key:
            return False
        self.after = other.after
        return True

    def redo(self) -> None:
        if self._pushed:
            self.controller.restore(self.after)
        self._pushed = True

    def undo(self) -> None:
        self.controller.restore(self.before)


def undoable(text: Label, merge: MergeKey | None = None) -> Callable[[F], F]:
    """Rend une méthode du contrôleur annulable.

    ``text`` complète « Annuler … » (chaîne, ou fonction des arguments). ``merge`` donne une clé :
    deux étapes consécutives de même clé fusionnent. Rien n'est empilé si la méthode lève une
    exception, renvoie ``False`` (saisie refusée) ou ne change rien. Les appels imbriqués
    (``new_alternative`` → ``add_alternative``) forment une seule étape.
    """

    def decorate(method: F) -> F:
        @functools.wraps(method)
        def wrapper(self: ProjectController, *args: Any, **kwargs: Any) -> Any:
            if self.history_depth:
                return method(self, *args, **kwargs)
            before = self.memento()
            label = text(self, *args, **kwargs) if callable(text) else text  # avant : un
            self.history_depth += 1  # élément supprimé n'aurait plus de nom
            try:
                result = method(self, *args, **kwargs)
            finally:
                self.history_depth -= 1
            after = self.memento()
            if result is not False and after != before:
                key = merge(*args, **kwargs) if merge else None
                self.undo_stack.push(SnapshotCommand(self, label, before, after, key))
            return result

        return cast(F, wrapper)  # même signature que la méthode décorée

    return decorate
