@echo off
rem Lance DeciCore avec l'environnement du projet, sans fenetre de console.
cd /d "%~dp0\06_Code\decicore"
start "" ".venv\Scripts\pythonw.exe" -m mcda_app
