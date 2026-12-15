# System Spisu Szkoleń

Prosta aplikacja do prowadzenia **kart szkoleń pracowników** i **ocen skuteczności szkoleń zewnętrznych**.
Działa na Twoim własnym komputerze, w przeglądarce internetowej. Nie potrzebuje internetu ani
żadnych dodatkowych programów poza Pythonem.

---

## Instalacja w 3 krokach

### 1. Zainstaluj Pythona (tylko raz, na każdym komputerze)

- **Windows:** wejdź na <https://www.python.org/downloads/>, pobierz instalator, uruchom go
  i **zaznacz opcję „Add Python to PATH”**, a potem kliknij *Install Now*.
- **macOS:** wejdź na <https://www.python.org/downloads/>, pobierz instalator i zainstaluj go
  (klikaj „Dalej”, nic nie zmieniaj).

### 2. Pobierz program

1. Na stronie tego projektu kliknij zielony przycisk **Code**, a potem **Download ZIP**.
2. Rozpakuj pobrany plik (kliknij prawym przyciskiem → *Wyodrębnij wszystko* / *Rozpakuj*).
3. Przenieś rozpakowany folder tam, gdzie chcesz go trzymać — np. do *Dokumentów*.

### 3. Uruchom

- **Windows:** dwuklik na pliku `start-windows.bat`
- **macOS:** dwuklik na pliku `start-mac.command`
  (przy pierwszym uruchomieniu system może zapytać o zgodę — kliknij *Otwórz*)

Po chwili sama otworzy się przeglądarka pod adresem **http://127.0.0.1:3000** — to jest Twój program.

---

## Pierwsze logowanie

| Login | Hasło |
|---|---|
| `admin` | `admin123` |

Po zalogowaniu **od razu zmień hasło**: w pasku u góry kliknij *Zmień hasło*.
To jedyne konto, jakie jest w programie na początku — konta pracowników zakładasz sam.

---

## Jak dodać pracownika

1. Zaloguj się jako administrator.
2. W pasku u góry kliknij **Użytkownicy**.
3. W części *Utwórz nowe konto* wpisz login, imię i nazwisko oraz hasło i kliknij *Utwórz konto*.
4. Pracownik loguje się swoim loginem i hasłem — widzi wtedy swoją kartę szkoleń.

## Co potrafi program

- **Karta szkoleń** — pracownik wpisuje datę (ręcznie albo z kalendarza), temat i uwagi.
  Numeracja L.P. nadaje się sama. Po zapisaniu wiersza nie da się już zmienić ani usunąć.
- **Ocena szkolenia** — po zapisaniu wiersza pojawia się podświetlony przycisk **OCENA**.
  Wypełnia się 6 kryteriów w skali 1–5, suma liczy się sama, a podpis jest opcjonalny.
- **Wydruk A4** — kartę szkoleń i ocenę można wydrukować (przycisk *Drukuj kartę (A4)* / *Drukuj ocenę (A4)*).
- **Panel administratora** — zakładanie kont, ustawianie haseł, podgląd i edycja szkoleń
  wszystkich pracowników (z filtrowaniem po loginie i nazwisku), dodawanie szkolenia za pracownika.

## Jak zatrzymać program

Zamknij okno, w którym program działa (czarne okno na Windows, okno terminala na macOS).

---

## Rozwiązywanie problemów

| Objaw | Co zrobić |
|---|---|
| „Nie znaleziono programu Python 3” | Zainstaluj Pythona (krok 1). Na Windows pamiętaj o zaznaczeniu *Add Python to PATH*. |
| Przeglądarka pokazuje „nie można połączyć” | Program nie jest uruchomiony — kliknij ponownie plik startowy. |
| „Port 3000 jest zajęty” | Inny program używa tego portu. Uruchom z terminala: `PORT=4000 python3 app.py` (macOS) albo `set PORT=4000 && python app.py` (Windows) i wejdź na <http://127.0.0.1:4000>. |
| Okno startowe od razu się zamyka | Uruchom program z terminala (`python3 app.py`), żeby zobaczyć komunikat o błędzie. |
| Nie pamiętam hasła administratora | Inny administrator może je ustawić w *Użytkownicy → Edytuj / hasło*. Jeśli jest tylko jedno konto, trzeba usunąć plik `karta-szkolen.db` — ale to kasuje wszystkie dane. |

## Gdzie są dane

Wszystko jest w jednym pliku **`karta-szkolen.db`** w folderze programu.
Kopia zapasowa to zwykłe skopiowanie tego pliku w inne miejsce.

---

## Dla chętnych

- Uruchomienie z terminala: `python3 app.py` (macOS) / `python app.py` (Windows).
- Testy automatyczne: `python3 test_dymny.py` — wymagają świeżej bazy i działającego serwera.
- Dostęp z innych komputerów w sieci lokalnej: `HOST=0.0.0.0 python3 app.py`, a potem wejście na
  `http://<adres-komputera>:3000`. Pamiętaj wtedy o mocnym haśle administratora.
- Wymagania: Python 3.8 lub nowszy, dowolna przeglądarka (Chrome, Edge, Firefox, Safari).
