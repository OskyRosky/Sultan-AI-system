#!/bin/bash

echo "======================================"
echo " SULTAN — STACK CHECK"
echo "======================================"
echo ""

echo "## Base tools"
echo "Homebrew: $(brew --version | head -n 1)"
echo "Git: $(git --version)"
echo "VS Code CLI:"
code --version | head -n 3
echo ""

echo "## Repository stage structure (V1 archive)"
for stage in \
  "00 Inicio" \
  "01 Blueprint + Memo" \
  "02 Data Platform" \
  "03 Feature Engineering" \
  "04 Research Layer" \
  "05 Strategy Engine" \
  "06 Backtesting Engine" \
  "07 Signal Fusion + LLM Motors" \
  "08 Risk Engine" \
  "09 Paper Trading" \
  "10 Dashboard + Monitoreo" \
  "11 Live Small + Escalamiento"
do
  if [ -d "V1/$stage" ]; then
    echo "V1/$stage: present"
  else
    echo "V1/$stage: missing"
  fi
done
echo ""

echo "## Python / pyenv"
echo "pyenv: $(pyenv --version)"
echo "Project Python:"
python --version
echo ".python-version:"
cat .python-version
echo "which python:"
which python
echo ""

echo "## Poetry"
echo "Poetry:"
poetry --version
echo "Poetry env:"
poetry env info
echo ""

echo "## PostgreSQL"
psql --version
brew services list | grep postgresql || true
pg_isready -h localhost -p 5432 || true
echo ""

echo "## Redis"
redis-server --version
brew services list | grep redis || true
echo ""

echo "## TA-Lib"
brew list ta-lib >/dev/null 2>&1 && echo "TA-Lib system: installed" || echo "TA-Lib system: not found"
echo ""

echo "## DBeaver"
brew list --cask dbeaver-community >/dev/null 2>&1 && echo "DBeaver: installed" || echo "DBeaver: not found"
echo ""

echo "## Poetry dependencies"
poetry show --top-level
echo ""

echo "## Import test"
poetry run python -c "import pandas, ccxt, duckdb, pyarrow, httpx, prefect, pandera, pydantic, talib, telegram, psycopg2, loguru; print('All Sultan Data Platform imports OK')"
echo ""

echo "======================================"
echo " CHECK COMPLETED"
echo "======================================"
