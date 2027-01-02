#!/bin/zsh -l
# Takes away the function of the technical measures, and nothing else. The prices stay. Double click.
cd "${0:A:h}/../../.." || exit 1
path=(/opt/homebrew/bin $HOME/.local/bin /usr/local/bin $path)
command -v poetry >/dev/null || { echo "No encuentro poetry en esta Mac."; exit 1; }
caffeinate -i poetry run python -B "V2/99 History/MARKET_DATA/install_indicators.py" rollback
echo; echo "Listo. Puedes cerrar esta ventana."
