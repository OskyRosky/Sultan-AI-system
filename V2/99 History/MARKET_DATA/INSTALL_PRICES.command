#!/bin/zsh -l
# Puts the prices for the web in PostgreSQL: two roles and four functions that only read. If anything is not right it stops, or goes back by itself. Double click.
cd "${0:A:h}/../../.." || exit 1
path=(/opt/homebrew/bin $HOME/.local/bin /usr/local/bin $path)
command -v poetry >/dev/null || { echo "No encuentro poetry en esta Mac."; exit 1; }
caffeinate -i poetry run python -B "V2/99 History/MARKET_DATA/install_prices.py" install
echo; echo "Listo. Puedes cerrar esta ventana."
