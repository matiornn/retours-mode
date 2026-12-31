@echo off
rem Double-clique sur ce fichier pour lancer l'application.
cd /d "%~dp0"

if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import streamlit, plotly, pandas, PIL" >nul 2>&1 && goto lancer
)

echo Premier lancement : installation en cours, compte quelques minutes.
set "PY=py -3"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && goto installer
set "PY=python"
%PY% -c "import sys; sys.exit(sys.version_info < (3, 11))" >nul 2>&1 && goto installer
echo Il faut Python 3.11 ou plus recent : https://www.python.org/downloads/
goto erreur

:installer
%PY% -m venv .venv || goto erreur
".venv\Scripts\python.exe" -m pip install -r requirements.txt || goto erreur

:lancer
echo L'application s'ouvre dans ton navigateur. Pour l'arreter : Ctrl+C.
".venv\Scripts\python.exe" -m streamlit run app.py --server.showEmailPrompt=false || goto erreur
exit /b 0

:erreur
echo.
echo L'application n'a pas pu se lancer. Lis le message ci-dessus.
pause
exit /b 1
