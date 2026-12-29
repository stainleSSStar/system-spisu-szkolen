# Instrukcja aktualizacji serwera — System Spisu Szkoleń (main)

Ta instrukcja jest przeznaczona dla administratorów, którzy aktualizują istniejący serwer z Systemem Spisu Szkoleń. Nie wymaga zaawansowanej znajomości Linuksa — wystarczy skopiować polecenia do terminala.

**Szacunkowy czas:** 10–15 minut.

**Zalecenie:** wykonaj aktualizację poza godzinami pracy użytkowników.

> **Ważne:** ta instrukcja dotyczy przejścia z wersji **v1.1.0** (commit `1477a44`) lub nowszej na najnowszą wersję z gałęzi `main`. Jeśli serwer działa na starszej wersji, zatrzymaj się i poproś administratora o pomoc.

> **Co się nie zmienia:** adres programu, port **80**, plik usługi systemd i miejsce przechowywania bazy danych. Nie trzeba ponownie konfigurować zapory ogniowej.

> **Baza danych:** nowa wersja sama dodaje brakujące kolumny do istniejącej bazy. Mimo to przed aktualizacją trzeba zrobić kopię zapasową.

---

## 1. Połącz się z serwerem

Połącz się z serwerem przez SSH, używając swojego konta administratora:

```bash
ssh twoja-nazwa@adres-serwera
```

Przykład:

```bash
ssh admin@192.168.1.50
```

Podaj hasło serwera. Podczas wpisywania hasła znaki nie będą widoczne — to normalne.

---

## 2. Sprawdź obecną wersję i zapisz numer commit-a

Wpisz:

```bash
cd /opt/system-spisu-szkolen
git log -1 --oneline
git rev-parse HEAD
```

Zapisz wynik obu poleceń. Drugi wynik to długi numer commit-a, który będzie potrzebny do awaryjnego cofnięcia aktualizacji.

Przykład:

```text
1477a44 Dodaj port 80, filtry użytkowników i instrukcję aktualizacji serwera
1477a4427778a9996c2d1be98716c151d36bc7c3
```

Jeśli `git log` pokazuje commit starszy niż `1477a44`, nie kontynuuj — ta instrukcja jest przygotowana dla v1.1.0 lub nowszej wersji.

---

## 3. Zatrzymaj program na czas aktualizacji

```bash
sudo systemctl stop system-spisu-szkolen
```

Podaj hasło administratora serwera, jeśli zostaniesz o nie poproszony.

---

## 4. Wykonaj kopię zapasową bazy danych

Wpisz:

```bash
DATA=$(date +%Y%m%d-%H%M%S)
sudo cp -a /opt/system-spisu-szkolen/karta-szkolen.db /opt/system-spisu-szkolen/karta-szkolen.db.kopia-$DATA
echo "Kopia zapasowa: $DATA"
```

Zapisz wartość `$DATA`, np. `20261229-141500`. Będzie potrzebna tylko w razie awaryjnego przywrócenia danych.

> **Nie usuwaj pliku `karta-szkolen.db`.** W nim znajdują się wszystkie konta, szkolenia i oceny.

---

## 5. Pobierz nową wersję programu

Wróć do folderu programu:

```bash
cd /opt/system-spisu-szkolen
```

Sprawdź, czy nie ma lokalnych zmian:

```bash
git status --short
```

Jeżeli polecenie nic nie wyświetli, można kontynuować. Jeżeli pokaże zmienione pliki, zatrzymaj się i skontaktuj się z administratorem — nie usuwaj tych zmian.

Pobierz najnowszą wersję z GitHuba:

```bash
git pull --ff-only origin main
```

Sprawdź nową wersję:

```bash
git log -1 --oneline
```

Nowa wersja powinna zawierać commit aplikacji:

```text
2d622c8 feat: add click-positioned custom calendar
```

Może być też nowszy commit dokumentacji lub kolejne poprawki — najważniejsze, że `git pull` zakończył się bez błędu.

---

## 6. Uruchom program ponownie

```bash
sudo systemctl start system-spisu-szkolen
sudo systemctl status system-spisu-szkolen --no-pager
```

Poprawny komunikat to:

```text
Active: active (running)
```

Aby wyjść z widoku statusu, naciśnij `q`.

---

## 7. Sprawdź program w przeglądarce

Otwórz dotychczasowy adres:

```text
http://adres-serwera
```

**Nie dodawaj `:3000` ani żadnego innego portu.**

Zaloguj się kontem administratora i sprawdź:

1. czy widzisz dotychczasowe konta, szkolenia i oceny;
2. czy karta szkoleń dopasowuje się do szerokości okna przeglądarki;
3. czy pole daty jest wyśrodkowane, a placeholder pokazuje dzisiejszą datę;
4. czy kalendarz otwiera się w miejscu kliknięcia;
5. czy lista rodzaju szkolenia pokazuje **Wewnętrzne / Zewnętrzne**;
6. czy w edycji własnego konta możesz zmienić rolę, status i ukrycie karty;
7. czy w edycji konta pracownika pole **Ukrywanie szkoleń** znajduje się obok statusu;
8. czy wydruk karty i oceny nadal działa.

---

## 8. Co zrobić, gdy coś nie działa?

### Program nie chce się uruchomić

Sprawdź status:

```bash
sudo systemctl status system-spisu-szkolen --no-pager
```

Sprawdź ostatnie komunikaty błędów:

```bash
sudo journalctl -u system-spisu-szkolen -n 100 --no-pager
```

Zachowaj komunikaty błędów — będą potrzebne administratorowi.

### `git pull` zgłasza lokalne zmiany

Nie usuwaj ich samodzielnie. Wróć do kroku 5, wykonaj:

```bash
git status --short
```

i skontaktuj się z administratorem.

### Brak dostępu z innych komputerów

Ta aktualizacja nie zmienia zapory ogniowej. Jeśli wcześniej działało, sprawdź, czy serwer nie został wyłączony:

```bash
sudo systemctl status system-spisu-szkolen --no-pager
```

---

## 9. Awaryjne cofnięcie aktualizacji

Wykonuj tylko wtedy, gdy nowa wersja nie działa poprawnie.

### 9.1. Zatrzymaj program

```bash
sudo systemctl stop system-spisu-szkolen
```

### 9.2. Przywróć poprzedni kod programu

Podstaw numer commit-a zapisany w kroku 2:

```bash
cd /opt/system-spisu-szkolen
git checkout OLD-COMMIT
```

Przykład:

```bash
git checkout 1477a4427778a9996c2d1be98716c151d36bc7c3
```

> To polecenie przełączy serwer na poprzedni kod. Nie usuwa bazy danych.

### 9.3. Uruchom program

```bash
sudo systemctl start system-spisu-szkolen
sudo systemctl status system-spisu-szkolen --no-pager
```

### 9.4. Przywrócenie najnowszej wersji po awaryjnym cofnięciu

Gdy problem zostanie rozwiązany, wróć do najnowszej wersji kodu:

```bash
cd /opt/system-spisu-szkolen
git checkout main
git pull --ff-only origin main
sudo systemctl restart system-spisu-szkolen
sudo systemctl status system-spisu-szkolen --no-pager
```

### 9.5. Przywrócenie bazy z kopii zapasowej

Robisz to tylko wtedy, gdy doszło do uszkodzenia danych. Nie przywracaj bazy przy zwykłym problemie z uruchomieniem programu.

Podstaw oznaczenie kopii z kroku 4:

```bash
sudo systemctl stop system-spisu-szkolen
sudo cp -a /opt/system-spisu-szkolen/karta-szkolen.db.kopia-DATA /opt/system-spisu-szkolen/karta-szkolen.db
sudo systemctl start system-spisu-szkolen
sudo systemctl status system-spisu-szkolen --no-pager
```

> **Uwaga:** przywrócenie kopii cofnie również wszystkie zmiany danych wykonane po jej utworzeniu.

---

## 10. Najważniejsze zasady

- zawsze wykonuj kopię bazy przed aktualizacją;
- nie usuwaj `karta-szkolen.db`;
- nie używaj `git clean` ani `git reset --hard`;
- nie zmieniaj pliku usługi ani portu podczas tej aktualizacji;
- po aktualizacji sprawdź, czy usługa ma status `active (running)`;
- adres programu pozostaje bez zmian: `http://adres-serwera`;
- jeśli coś jest niejasne, zachowaj komunikaty błędów i skontaktuj się z administratorem.
