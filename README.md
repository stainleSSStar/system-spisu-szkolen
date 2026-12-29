# System Spisu Szkoleń

Prosta aplikacja webowa do prowadzenia **kart szkoleń pracowników**, **ocen skuteczności szkoleń zewnętrznych** i **wydruków A4**. Ma responsywną kartę szkoleń, kalendarz otwierany w miejscu kliknięcia oraz panel administratora.

Program stawia się na **jednym komputerze — serwerze**, a wszyscy pracownicy korzystają z niego przez
zwykłą przeglądarkę internetową. U siebie nic nie instalują — wystarczy, że znają adres.

---

## Wariant A — serwer centralny (Linux) — zalecany

Docelowy system to Linux. Poniższe kroki wykonujesz **jeden raz**, na serwerze.

### 1. Zainstaluj Pythona

| System | Polecenie w terminalu |
|---|---|
| Ubuntu / Debian | `sudo apt update && sudo apt install -y python3 git` |
| Fedora | `sudo dnf install -y python3 git` |
| Arch | `sudo pacman -S python git` |
| openSUSE | `sudo zypper install python3 git` |

### 2. Skopiuj projekt na serwer

```
sudo git clone https://github.com/stainleSSStar/system-spisu-szkolen.git /opt/system-spisu-szkolen
sudo chown -R $USER:$USER /opt/system-spisu-szkolen
```

*(Jeśli serwer nie ma dostępu do internetu, skopiuj rozpakowany folder z innego komputera —
np. przez pendrive lub `scp`.)*

### 3. Uruchom program jako usługę — będzie startował sam po każdym restarcie

```
sudo cp /opt/system-spisu-szkolen/system-spisu-szkolen.service /etc/systemd/system/
sudo nano /etc/systemd/system/system-spisu-szkolen.service
```

W otwartym pliku wpisz swoją nazwę użytkownika w polu `User=` (zapisz: Ctrl+O, Enter, wyjdź: Ctrl+X),
a potem:

```
sudo systemctl daemon-reload
sudo systemctl enable --now system-spisu-szkolen
sudo systemctl status system-spisu-szkolen
```

### 4. Pozwól, żeby program był widoczny w sieci

| System | Polecenie |
|---|---|
| Ubuntu / Debian | `sudo ufw allow 80/tcp` |
| Fedora | `sudo firewall-cmd --add-port=80/tcp --permanent && sudo firewall-cmd --reload` |

Na Arch i openSUSE zapora (firewalld, ufw albo inna) musi również przepuszczać port **80/tcp** —
w ustawieniach zapory dodaj regułę zezwalającą na ten port w sieci lokalnej.

### 5. Gotowe

Sprawdź adres serwera:

```
hostname -I
```

Wszyscy pracownicy otwierają w przeglądarce: **`http://<adres-serwera>`** — i to wszystko.

### Szybki test bez instalowania usługi

```
cd /opt/system-spisu-szkolen
./start-linux.sh
```

Program działa do momentu zamknięcia terminala (albo naciśnięcia Ctrl+C).

---

## Wariant B — program na jednym komputerze

Jeśli na razie chcesz sprawdzić program u siebie, bez serwera.

### Windows

1. Zainstaluj Pythona ze strony <https://www.python.org/downloads/> — podczas instalacji
   **zaznacz opcję „Add Python to PATH”**.
2. Pobierz projekt: zielony przycisk **Code** → **Download ZIP** → rozpakuj.
3. Dwuklik na pliku `start-windows.bat`.

### macOS

1. Zainstaluj Pythona ze strony <https://www.python.org/downloads/>.
2. Pobierz projekt: zielony przycisk **Code** → **Download ZIP** → rozpakuj.
3. Dwuklik na pliku `start-mac.command` (przy pierwszym uruchomieniu kliknij *Otwórz*).

Na macOS port 80 wymaga uprawnień administratora. Jeśli dwuklik nie wystarcza, uruchom w Terminalu:

```
sudo env KARTA_BEZ_PRZEGLADARKI=1 python3 app.py
```

Program będzie wtedy dostępny w sieci lokalnej pod adresem `http://<adres-Maca>`.

### Linux (komputer z pulpitem)

1. Zainstaluj Pythona (tabela w wariancie A, krok 1).
2. Pobierz i rozpakuj projekt.
3. W terminalu:

```
cd ~/system-spisu-szkolen
chmod +x start-linux.sh
./start-linux.sh
```

Przeglądarka otworzy się sama pod adresem `http://127.0.0.1`.

---

## Pierwsze logowanie

| Login | Hasło |
|---|---|
| `admin` | `admin123` |

Po zalogowaniu **od razu zmień hasło**: w pasku u góry kliknij *Zmień hasło*.
To jedyne konto, jakie jest w programie na początku — konta pracowników zakładasz sam.

## Jak dodać pracownika

1. Zaloguj się jako administrator.
2. W pasku u góry kliknij **Użytkownicy**.
3. W części *Utwórz nowe konto* wpisz login, imię i nazwisko oraz hasło i kliknij *Utwórz konto*.
4. Pracownik otwiera adres programu, loguje się i widzi swoją kartę szkoleń.

## Co potrafi program

- **Karta szkoleń** — pracownik wpisuje datę ręcznie albo z kalendarza, temat i wybiera rodzaj szkolenia: wewnętrzne lub zewnętrzne.
  Kalendarz otwiera się w miejscu kliknięcia, a pola dopasowują się do szerokości monitora i przeglądarki.
  Numeracja Lp. nadaje się sama. Użytkownik nie może zmieniać ani usuwać zapisanych wierszy — może to zrobić administrator.
- **Ocena szkolenia** — po zapisaniu wiersza pojawia się podświetlony przycisk **OCENA**.
  Wypełnia się 4 kryteria w skali 1–5, suma liczy się sama, a podpis jest opcjonalny.
- **Wydruk A4** — kartę i ocenę można wydrukować (*Drukuj kartę (A4)* / *Drukuj ocenę (A4)*).
  Przed drukiem można edytować numer dokumentu i datę wydania wyświetlane w prawym górnym rogu.
- **Panel administratora** — zakładanie kont, ustawianie haseł, podgląd i edycja szkoleń
  wszystkich pracowników (z filtrowaniem po loginie i nazwisku oraz wielokrotnym wyborem
  użytkowników z tabel administratorów i zwykłych użytkowników), dodawanie i usuwanie szkoleń.
  Administrator może edytować również własne konto. W edycji konta można ukryć danemu użytkownikowi
  panel **Karta szkoleń** za pomocą pola **Ukrywanie szkoleń**.
- **Bezpieczne zapisy równoległe** — numeracja Lp. nie duplikuje się przy jednoczesnych zapisach,
  a system nie pozwoli zdemotować ani dezaktywować ostatniego aktywnego administratora.

## Jak zatrzymać program

- Wariancie A (usługa): `sudo systemctl stop system-spisu-szkolen`
- Wariancie B: zamknij okno terminala albo naciśnij Ctrl+C.

## Jak zaktualizować program na serwerze

Pełna instrukcja krok po kroku, napisana dla administratorów bez zaawansowanej znajomości Linuksa, znajduje się w pliku:

**[INSTRUKCJA-AKTUALIZACJI.md](INSTRUKCJA-AKTUALIZACJI.md)**

Instrukcja obejmuje kopię zapasową bazy, pobranie nowej wersji z gałęzi `main`, ponowne uruchomienie programu, sprawdzenie działania i awaryjne cofnięcie aktualizacji. Przy tej aktualizacji nie zmienia się port ani plik usługi.

---

## Rozwiązywanie problemów

| Objaw | Co zrobić |
|---|---|
| „Nie znaleziono programu Python 3” | Zainstaluj Pythona (krok 1 wariantu A). Na Windows zaznacz *Add Python to PATH*. |
| Przeglądarka pokazuje „nie można połączyć” | Program nie działa. Sprawdź: `sudo systemctl status system-spisu-szkolen`. |
| Działa na serwerze, ale nie u pracowników | Zapora ogniowa blokuje port 80 — wykonaj krok 4. Sprawdź też, czy usługa ma `Environment=HOST=0.0.0.0`. |
| „Port 80 jest zajęty” | Inny program używa portu. Zmień port: w pliku usługi wpisz `Environment=PORT=4000`, a potem `sudo systemctl daemon-reload && sudo systemctl restart system-spisu-szkolen`. |
| macOS: brak uprawnień do portu 80 | Uruchom program z uprawnieniami administratora: `sudo env KARTA_BEZ_PRZEGLADARKI=1 python3 app.py`. |
| Nie pamiętam hasła administratora | Inny administrator ustawi je w *Użytkownicy → Edytuj / hasło*. Jeśli jest tylko jedno konto, trzeba usunąć plik `karta-szkolen.db` — ale to kasuje wszystkie dane. |

## Gdzie są dane

Wszystko jest w jednym pliku **`karta-szkolen.db`** w folderze programu (na serwerze:
`/opt/system-spisu-szkolen/karta-szkolen.db`). Kopia zapasowa to zwykłe skopiowanie tego pliku
w inne miejsce.

## Bezpieczeństwo

- Zmień hasło administratora zaraz po pierwszym logowaniu.
- Program jest dostępny dla każdego, kto widzi serwer w sieci — nie wystawiaj go bezpośrednio
  do internetu. Jeśli musi być dostępny spoza sieci lokalnej, postaw przed nim serwer proxy
  z szyfrowaniem HTTPS albo użyj dostępu przez VPN.

---

## Dla chętnych

- Testy automatyczne: `python3 test_dymny.py` — wymagają świeżej bazy i działającego serwera.
- Test kalendarza: `node test-kalendarz.js` — opcjonalny, wymaga Node.js.
- Test obciążeniowy: `python3 test-wspolbieznosc.py` — 12 pracowników zapisuje szkolenia w tej samej
  chwili (60 zapisów naraz); sprawdza, że numery Lp. się nie duplikują. Też wymaga świeżej bazy.
- Wymagania: Python 3.8 lub nowszy, dowolna przeglądarka (Chrome, Edge, Firefox, Safari).
- Program obsługuje spokojnie kilkadziesiąt osób pracujących jednocześnie — sprawdzone testem
  60 równoczesnych zapisów na jednym serwerze. Przy setkach osób naraz rozważ mocniejszy serwer.
