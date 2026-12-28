#!/usr/bin/env bash
set -euo pipefail
set +x
cd -- "$(dirname -- "$0")"
if [[ ! -d /run/systemd/system || $EUID -eq 0 ]]; then
    echo "Ejecuta como usuario normal en Ubuntu con systemd y sudo." >&2
    exit 1
fi
python3 -c 'import sys; sys.exit(sys.version_info < (3,10))' || { echo "Se necesita Python 3.10 o posterior"; exit 1; }
modelo=$(python3 ollama_us.py --probar)
echo "Prueba de Ollama superada con $modelo."
if ! python3 -c 'import ensurepip' 2>/dev/null; then
    sudo apt-get install -y python3-venv
fi
umask 022
base=/opt/normativas-us
config=/etc/normativas-us
unidad=/etc/systemd/system/normativas-us.service
if [[ -f $unidad ]] && ! grep -q '/opt/normativas-us/current' "$unidad"; then
    echo "Ya hay otra unidad con ese nombre. Se cancela la instalación." >&2
    exit 1
fi
sudo install -d -m 755 "$base"
sudo install -d -m 700 "$config"
destino=$(sudo mktemp -d "$base/version.XXXXXXXX")
sudo chown "$(id -u):$(id -g)" "$destino"
cp menu_us.py bienvenida.jpg test_menu.py bot.py base_datos.py catalogo.json consultas.py recuperar.py ollama_us.py actualizar.py revision.py test_bot.py test_ollama.py requirements.txt "$destino/"
python3 -m venv "$destino/.venv"
py="$destino/.venv/bin/python"
"$py" -m pip install --disable-pip-version-check -q -r "$destino/requirements.txt"
(cd "$destino" && "$py" -m unittest -q)
if sudo test -s "$config/telegram" && [[ ${1:-} != --nuevo-token ]]; then
    echo "Se reutiliza la credencial de normativas-us."
else
    read -rsp 'Token exclusivo del bot de normativas (entrada oculta): ' token </dev/tty
    echo
    printf '%s' "$token" | "$py" -c '
import asyncio, sys, re
from telegram import Bot
async def validar():
    token = sys.stdin.read().strip()
    if not re.fullmatch(r"[0-9]+:[A-Za-z0-9_-]+",token):
        sys.exit("Formato de token incorrecto.")
    try:
        async with Bot(token) as bot:
            if (await bot.get_webhook_info()).url:
                sys.exit("El bot ya tiene un webhook activo. Usa otro token.")
            print("Telegram verificado: @" + bot.username)
    except Exception:
        sys.exit("No se pudo validar Telegram. Comprueba el token y la conectividad.")
asyncio.run(validar())'
    sudo -v
    printf '%s' "$token" | sudo -n tee "$config/telegram.tmp" >/dev/null
    sudo chmod 600 "$config/telegram.tmp"
    sudo mv -f "$config/telegram.tmp" "$config/telegram"
    unset token
fi
sudo -v
printf 'US_OLLAMA_MODEL=%s\n' "$modelo" | sudo -n tee "$config/modelo" >/dev/null
sudo chmod 600 "$config/modelo"
if [[ -f "$base/current/textos.local.json" ]] && cmp -s catalogo.json "$base/current/catalogo.json"; then
    install -m 644 "$base/current/textos.local.json" "$destino/textos.local.json"
fi
sudo chown -R root:root "$destino"
sudo chmod 755 "$destino"
sudo install -m 644 normativas-us.service "$unidad"
anterior=$(readlink "$base/current" || true)
sudo ln -sfnT "$destino" "$base/current"
sudo systemctl daemon-reload
sudo systemctl enable normativas-us.service
if ! sudo systemctl restart normativas-us.service || ! sleep 6 || ! systemctl is-active --quiet normativas-us.service; then
    echo "No arrancó normativas-us. Revisa sudo journalctl -u normativas-us -n 30" >&2
    if [[ -n $anterior ]]; then
        sudo ln -sfnT "$anterior" "$base/current"
        sudo systemctl restart normativas-us.service
    fi
    exit 1
fi
echo "Servicio normativas-us activo. En privado prueba ¿Cómo reviso mi nota?"
