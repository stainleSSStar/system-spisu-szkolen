#!/bin/sh
# System Spisu Szkoleń — uruchamianie na macOS.
# Dwuklik na tym pliku startuje program i otwiera go w przeglądarce.
# Aby zatrzymać program, zamknij to okno albo naciśnij Ctrl+C.

cd "$(dirname "$0")" || exit 1

PORT="${PORT:-80}"
HOST="${HOST:-0.0.0.0}"
export PORT HOST

if [ "$PORT" = "80" ]; then
  URL="http://127.0.0.1"
else
  URL="http://127.0.0.1:$PORT"
fi

if ! command -v python3 >/dev/null 2>&1; then
  echo "Nie znaleziono programu Python 3."
  echo "Zainstaluj go ze strony https://www.python.org/downloads/ i uruchom ten plik ponownie."
  printf "Naciśnij Enter, aby zamknąć to okno. "
  read -r _
  exit 1
fi

# KARTA_BEZ_PRZEGLADARKI=1 wyłącza automatyczne otwieranie przeglądarki (np. do testów).
if [ -z "$KARTA_BEZ_PRZEGLADARKI" ]; then
  ( sleep 2; open "$URL" ) &
fi

exec python3 app.py
