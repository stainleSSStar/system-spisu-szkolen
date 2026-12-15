#!/bin/sh
# System Spisu Szkoleń — uruchamianie na Linux.
# Uruchom ten plik (dwuklik albo ./start-linux.sh), a potem otwórz adres w przeglądarce.
# Aby zatrzymać program, naciśnij Ctrl+C albo zamknij okno terminala.
#
# Udostępnienie w sieci lokalnej:
#     HOST=0.0.0.0 ./start-linux.sh
# Wtedy inni otwierają http://<adres-tego-komputera>:3000

cd "$(dirname "$0")" || exit 1

PORT="${PORT:-3000}"
HOST="${HOST:-127.0.0.1}"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Nie znaleziono programu Python 3. Zainstaluj go:"
  echo "  Ubuntu / Debian:  sudo apt install -y python3"
  echo "  Fedora:           sudo dnf install -y python3"
  echo "  Arch:             sudo pacman -S python"
  echo "  openSUSE:         sudo zypper install python3"
  printf "Naciśnij Enter, aby zamknąć to okno. "
  read -r _
  exit 1
fi

# KARTA_BEZ_PRZEGLADARKI=1 wyłącza automatyczne otwieranie przeglądarki (np. na serwerze bez pulpitu).
if [ -z "$KARTA_BEZ_PRZEGLADARKI" ] && command -v xdg-open >/dev/null 2>&1; then
  ( sleep 2; xdg-open "http://127.0.0.1:$PORT" >/dev/null 2>&1 ) &
fi

echo "System Spisu Szkoleń działa pod adresem: http://$HOST:$PORT"
if [ "$HOST" = "0.0.0.0" ]; then
  IP="$(hostname -I 2>/dev/null | awk '{print $1}')"
  [ -z "$IP" ] && IP="$(hostname -i 2>/dev/null | awk '{print $1}')"
  if [ -n "$IP" ]; then
    echo "Inne komputery w sieci otwierają: http://$IP:$PORT"
  else
    echo "Inne komputery w sieci otwierają: http://<adres-tego-komputera>:$PORT"
    echo "Adres sprawdzisz poleceniem: hostname -I"
  fi
else
  echo "Aby udostępnić program w sieci, uruchom: HOST=0.0.0.0 ./start-linux.sh"
fi

exec python3 app.py
