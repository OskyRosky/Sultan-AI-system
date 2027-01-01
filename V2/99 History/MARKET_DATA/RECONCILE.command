#!/bin/zsh -l
# Compares PostgreSQL with the files and with Binance. It only reads. Double click; the answer is written in POSTGRES_RECONCILIATION.md, in this folder.
cd "${0:A:h}/../../.." || exit 1
path=(/opt/homebrew/bin $HOME/.local/bin /usr/local/bin $path)
command -v poetry >/dev/null || { echo "No encuentro poetry en esta Mac."; exit 1; }
echo "Comparando la base con los archivos y con Binance. Solo lee. Menos de un minuto..."
poetry run python -B "V2/99 History/MARKET_DATA/reconcile.py"
echo; echo "Listo. Puedes cerrar esta ventana."
