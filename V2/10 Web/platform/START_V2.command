#!/bin/zsh -l
# Opens the V2 platform in Chrome. The first time it installs the fixed versions of package-lock.json and builds. Only this Mac can reach it.
setopt null_glob
app="${0:A:h}"
url="http://127.0.0.1:3001"
export NEXT_TELEMETRY_DISABLED=1
[[ -s "$HOME/.nvm/nvm.sh" ]] && source "$HOME/.nvm/nvm.sh"
path=(/opt/homebrew/bin /opt/homebrew/opt/node*/bin /usr/local/bin $path)
show() { open -a "Google Chrome" "$url" 2>/dev/null || open "$url"; }
fail() { echo; echo "$1"; exit 1; }

cd "$app" || exit 1
command -v node >/dev/null || fail "No encuentro Node en esta Mac."

# A fingerprint of what is built, to know if it has to be built again.
now=$(cat package-lock.json next.config.ts tsconfig.json postcss.config.mjs src/**/*(.) | shasum -a 256 | cut -c1-64)
lock=$(shasum -a 256 package-lock.json | cut -c1-64)
built=$(cat .next/sultan-source 2>/dev/null)

if curl -s -m 3 "$url" | grep -q "AI Trading System V2"; then
  [[ "$now" == "$built" ]] && { echo "V2 ya estaba abierta: $url"; show; exit 0; }
  fail "V2 esta abierta con una version anterior. Cierra su ventana y vuelve a abrir este archivo."
fi
lsof -nP -iTCP:3001 -sTCP:LISTEN >/dev/null 2>&1 && fail "Otro programa usa el puerto 3001. No lo cierro. V2 no se abrio."

if [[ "$now" != "$built" || "$lock" != "$(cat node_modules/.sultan-lock 2>/dev/null)" ]]; then
  # The daily job of Build runs at these hours: nothing heavy from 5 minutes before to 30 after.
  minute=$(( $(TZ=America/Costa_Rica date +%-H) * 60 + $(TZ=America/Costa_Rica date +%-M) ))
  for run in 430 570 610 850 1090; do
    (( minute >= run - 5 && minute < run + 30 )) && fail "Hay una corrida de Build a esta hora. Vuelve a abrir este archivo en $(( run + 30 - minute )) minutos."
  done
  if [[ "$lock" != "$(cat node_modules/.sultan-lock 2>/dev/null)" ]]; then
    echo "Instalando, solo la primera vez..."
    npm ci --no-audit --no-fund || fail "La instalacion fallo."
    print -r -- "$lock" > node_modules/.sultan-lock
  fi
  echo "Preparando la aplicacion..."
  npm run build || fail "La preparacion fallo."
  print -r -- "$now" > .next/sultan-source
fi

( for i in {1..40}; do sleep 0.5; curl -s -m 2 "$url" | grep -q "AI Trading System V2" && { show; break; }; done ) &
echo; echo "V2 en $url"; echo "Para cerrarla: cierra esta ventana."
exec node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3001
