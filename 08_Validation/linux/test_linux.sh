#!/bin/sh
# Vérification Linux de DeciCore (ENF-09) dans un conteneur Debian propre.
set -e -o pipefail 2>/dev/null || set -e
echo "=== Système ==="; . /etc/os-release; echo "$PRETTY_NAME"; python --version
mkdir -p /work && cd /work
tar -C /src --exclude=.venv --exclude=__pycache__ --exclude='*.egg-info' -cf - . | tar -xf -
export PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_ROOT_USER_ACTION=ignore

echo "=== Étape 1 : cœur seul, SANS PySide6 ==="
pip install -q numpy pandas SQLAlchemy openpyxl pytest pymcdm
pip install -q --no-deps -e .
python - <<'EOF'
import importlib.util, sys
assert importlib.util.find_spec("PySide6") is None, "PySide6 ne devrait pas être installé"
import mcda_core
from mcda_core.io.samples import project_example  # noqa: F401
from mcda_core.methods import SAW, TOPSIS, AHP, ELECTRE2, PROMETHEE2  # noqa: F401
print("mcda_core importé sans PySide6 :", "PySide6" not in sys.modules)
EOF
python -m pytest -p no:cacheprovider -o addopts= -q tests/unit tests/validation tests/edge_cases tests/integration 2>&1 | tail -1; echo "code retour pytest (coeur) : $?"

echo "=== Étape 2 : application complète (PySide6, écran virtuel) ==="
apt-get update -qq >/dev/null && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq libgl1 libegl1 libxkbcommon0 libfontconfig1 libdbus-1-3 libglib2.0-0 >/dev/null
pip install -q "PySide6>=6.8" plotly matplotlib reportlab
QT_QPA_PLATFORM=offscreen python -m pytest -p no:cacheprovider -o addopts= -q 2>&1 | tail -1
