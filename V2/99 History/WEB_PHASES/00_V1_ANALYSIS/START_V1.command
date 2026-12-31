#!/bin/zsh -l
# Opens the V1 prototype in Chrome. Installs nothing, builds nothing, changes no file of V1. Only this Mac can reach it.
setopt null_glob
here="${0:A:h}"
app="${here:h:h:h:h}/V1/10 Dashboard + Monitoreo/prototype"
url="http://127.0.0.1:3000"
export NEXT_TELEMETRY_DISABLED=1
[[ -s "$HOME/.nvm/nvm.sh" ]] && source "$HOME/.nvm/nvm.sh"
path=(/opt/homebrew/bin /opt/homebrew/opt/node*/bin /usr/local/bin $path)
show() { open -a "Google Chrome" "$url" 2>/dev/null || open "$url"; }

if curl -s -m 3 "$url" | grep -q "SULTAN"; then echo "V1 ya estaba abierto: $url"; show; exit 0; fi
if lsof -nP -iTCP:3000 -sTCP:LISTEN >/dev/null 2>&1; then echo "Otro programa usa el puerto 3000. No lo cierro. V1 no se abrio."; exit 1; fi
command -v node >/dev/null || { echo "No encuentro Node en esta Mac."; exit 1; }
[[ -f "$app/.next/BUILD_ID" ]] || { echo "Falta la version compilada de V1 en: $app"; exit 1; }

cd "$app" || exit 1
( for i in {1..40}; do sleep 0.5; curl -s -m 2 "$url" | grep -q "SULTAN" && { show; break; }; done ) &
echo "V1 en $url"
echo "Para cerrarlo: cierra esta ventana."
exec node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3000
