# DeciCore

Logiciel générique d'aide à la décision multicritère — TP MOAD, École Militaire Polytechnique, 2025-2026.

- `src/mcda_core` : cœur de calcul (modèle, validation, méthodes, agrégation, sensibilité), sans interface graphique.
- `src/mcda_app` : application de bureau PySide6.

## Installation (Windows, PowerShell)

```powershell
py -3.13 -m venv .venv
.venv\Scripts\Activate.ps1
pip install -e ".[app,dev]"
```

## Commandes

```powershell
pytest --cov            # tests + couverture de mcda_core
ruff check src tests    # style
mypy                    # typage strict de mcda_core
decicore                # lance l'application
```
