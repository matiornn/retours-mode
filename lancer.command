#!/bin/bash
# Double-clique sur ce fichier pour lancer l'application (Mac).
cd "$(dirname "$0")" || exit 1
unset PYTHONPATH PYTHONHOME

fin() { echo; echo "$1"; read -r -p "Appuie sur Entrée pour fermer."; exit 1; }
assez_recent() { "$1" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; }

if ! .venv/bin/python -c "import streamlit, plotly, pandas, PIL" 2>/dev/null; then
  echo "Premier lancement : installation en cours, compte quelques minutes."
  PY=""
  for p in /opt/homebrew/bin/python3.1{3,2,1} /Library/Frameworks/Python.framework/Versions/3.1{3,2,1}/bin/python3 \
           /opt/anaconda3/bin/python3 /opt/homebrew/bin/python3 /usr/local/bin/python3 "$(command -v python3)"; do
    if [ -x "$p" ] && assez_recent "$p"; then PY="$p"; break; fi
  done
  if [ -n "$PY" ]; then
    echo "Python utilisé : $PY"
    "$PY" -m venv .venv || fin "L'environnement Python n'a pas pu être créé."
  elif [ -x /opt/anaconda3/bin/conda ]; then
    /opt/anaconda3/bin/conda create -y -p "$PWD/.venv" python=3.12 || fin "Conda n'a pas pu installer Python 3.12."
  else
    fin "Il faut Python 3.11 ou plus récent : https://www.python.org/downloads/"
  fi
  .venv/bin/python -m pip install -r requirements.txt || fin "L'installation a échoué. Le message ci-dessus dit pourquoi."
fi

echo "L'application s'ouvre dans ton navigateur. Pour l'arrêter : Ctrl+C."
.venv/bin/python -m streamlit run app.py --server.showEmailPrompt=false || fin "L'application s'est arrêtée."
