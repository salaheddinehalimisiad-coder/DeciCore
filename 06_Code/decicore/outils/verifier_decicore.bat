@echo off
chcp 65001 >nul
title DeciCore - verification
cd /d "%~dp0\06_Code\decicore"
set "LOG=%~dp0\06_Code\decicore\verif_log.txt"
echo === DeciCore : verification %date% %time% === > "%LOG%"
call .venv\Scripts\activate.bat

echo [1/6] Python
echo --- python >> "%LOG%"
where python >> "%LOG%" 2>&1
python --version >> "%LOG%" 2>&1

echo [2/6] Installation : faite seulement si elle manque (pas d'acces Internet sinon)
echo --- installation >> "%LOG%"
python -m pip show decicore >nul 2>&1
if errorlevel 1 goto installer
echo deja installe en mode editable : rien a faire >> "%LOG%"
goto installe
:installer
python -m pip install -q -e .[app,dev] >> "%LOG%" 2>&1
:installe
python -c "import mcda_app, os; print('mcda_app charge depuis', os.path.dirname(mcda_app.__file__))" >> "%LOG%" 2>&1

echo [3/6] Tests (environ 1 minute)
echo --- pytest >> "%LOG%"
python -m pytest -p no:cacheprovider >> "%LOG%" 2>&1
echo code retour pytest : %errorlevel% >> "%LOG%"

echo [4/6] Style (ruff)
echo --- ruff >> "%LOG%"
python -m ruff check src tests >> "%LOG%" 2>&1

echo [5/6] Types (mypy) : la premiere fois 1 a 3 minutes, ne pas fermer
echo --- mypy >> "%LOG%"
python -m mypy >> "%LOG%" 2>&1

echo [6/6] Fenetre : DeciCore s'ouvre puis se ferme tout seul
echo --- fenetre >> "%LOG%"
python verif_fenetre.py >> "%LOG%" 2>&1

echo === FIN === >> "%LOG%"
echo.
echo Termine. Le resultat est dans 06_Code\decicore\verif_log.txt
pause
