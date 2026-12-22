# Instrukcja aktualizacji serwera — System Spisu Szkoleń v1.1.0

Ta instrukcja jest przeznaczona dla administratorów, którzy aktualizują istniejący serwer z Systemem Spisu Szkoleń. Nie wymaga zaawansowanej znajomości Linuksa — wystarczy skopiować polecenia do terminala.

**Szacunkowy czas:** 10–15 minut.

**Zalecenie:** wykonaj aktualizację poza godzinami pracy użytkowników.

> **Ważne:** w nowej wersji program domyślnie działa na porcie **80**. Adres w przeglądarce zmieni się z `http://adres-serwera:3000` na `http://adres-serwera` — bez `:3000`.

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
```

Zapisz wynik, np.:

```text
92d4b58 Naprawa numeracji L.P. przy rownoczesnych zapisach...
```

Ten numer commit-a może być potrzebny do awaryjnego cofnięcia aktualizacji.

---

## 3. Zatrzymaj program na czas aktualizacji

```bash
sudo systemctl stop system-spisu-szkolen
```

Podaj hasło administratora serwera, jeśli zostaniesz o nie poproszony.

---

## 4. Wykonaj kopie zapasowe

### 4.1. Zapisz nazwę użytkownika usługi

Przed podmianą pliku usługi sprawdź, jaki użytkownik jest wpisany w `User=`:

```bash
grep '^User=' /etc/systemd/system/system-spisu-szkolen.service
```

Zapisz wynik, np.:

```text
User=admin
```

### 4.2. Zrób kopię bazy danych

```bash
DATA=$(date +%Y%m%d-%H%M%S)
sudo cp -a /opt/system-spisu-szkolen/karta-szkolen.db /opt/system-spisu-szkolen/karta-szkolen.db.kopia-$DATA
```

### 4.3. Zrób kopię pliku usługi

```bash
sudo cp -a /etc/systemd/system/system-spisu-szkolen.service /etc/systemd/system/system-spisu-szkolen.service.kopia-$DATA
```

### 4.4. Zapisz oznaczenie kopii

```bash
echo "Kopia zapasowa: $DATA"
```

Zapisz wartość `$DATA`, np. `20261222-183500`. Będzie potrzebna w razie cofania aktualizacji.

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

Jeśli polecenie nic nie wyświetli, można kontynuować. Jeśli pokaże zmienione pliki, zatrzymaj się i skontaktuj się z administratorem — nie usuwaj tych zmian.

Pobierz najnowszą wersję z GitHuba:

```bash
git pull --ff-only origin main
```

Sprawdź nową wersję:

```bash
git log -1 --oneline
```

---

## 6. Zaktualizuj plik usługi systemd

To kroki najważniejsze: sama aktualizacja kodu nie zmieni pliku usługi w `/etc/systemd/system`.

Skopiuj nowy plik usługi:

```bash
sudo cp /opt/system-spisu-szkolen/system-spisu-szkolen.service /etc/systemd/system/system-spisu-szkolen.service
```

Otwórz plik do edycji:

```bash
sudo nano /etc/systemd/system/system-spisu-szkolen.service
```

W pliku znajdź linię:

```ini
User=twoja_nazwa_uzytkownika
```

Zamień `twoja_nazwa_uzytkownika` na nazwę zapisaną w kroku 4.1, np.:

```ini
User=admin
```

Sprawdź też, czy ścieżki są poprawne:

```ini
WorkingDirectory=/opt/system-spisu-szkolen
ExecStart=/usr/bin/python3 /opt/system-spisu-szkolen/app.py
```

Zapisz plik:

- naciśnij `Ctrl+O`,
- naciśnij `Enter`,
- wyjdź przez `Ctrl+X`.

---

## 7. Wczytaj nową usługę i uruchom program

```bash
sudo systemctl daemon-reload
sudo systemctl enable system-spisu-szkolen
sudo systemctl start system-spisu-szkolen
```

Sprawdź status:

```bash
sudo systemctl status system-spisu-szkolen --no-pager
```

Poprawny komunikat to:

```text
Active: active (running)
```

Aby wyjść z widoku statusu, naciśnij `q`.

---

## 8. Otwórz port 80 w zaporze ogniowej

Wykonaj polecenie odpowiednie dla swojego systemu.

### Ubuntu / Debian

```bash
sudo ufw allow 80/tcp
```

### Fedora

```bash
sudo firewall-cmd --add-port=80/tcp --permanent
sudo firewall-cmd --reload
```

### Arch Linux / openSUSE

Otwórz ustawienia swojej zapory ogniowej i dodaj regułę zezwalającą na port **80/TCP** w sieci lokalnej.

---

## 9. Sprawdź adres i zaloguj się

Sprawdź adres IP serwera:

```bash
hostname -I
```

Otwórz w przeglądarce:

```text
http://adres-serwera
```

Przykład:

```text
http://192.168.1.50
```

**Nie dodawaj `:3000`.**

Zaloguj się kontem administratora i sprawdź:

1. czy widzisz **Szkolenia wszystkich użytkowników**;
2. czy na górze są dwie tabele: **Administratorzy** i **Użytkownicy**;
3. czy możesz zaznaczyć kilka osób i kliknąć **Filtruj**;
4. czy w Karcie Szkoleń działa lista **Szkolenie wewnętrzne / Szkolenie zewnętrzne**;
5. czy w wydrukach A4 w prawym górnym rogu są edytowalne numery ZDPO.

---

## 10. Co zrobić, gdy coś nie działa?

### Program nie chce się uruchomić

Sprawdź status:

```bash
sudo systemctl status system-spisu-szkolen --no-pager
```

Sprawdź ostatnie komunikaty błędów:

```bash
sudo journalctl -u system-spisu-szkolen -n 100 --no-pager
```

### Brak dostępu z innych komputerów

Sprawdź, czy port 80 jest otwarty w zaporze ogniowej. Powtórz polecenia z kroku 8.

### Komunikat, że port 80 jest zajęty

Sprawdź, co korzysta z portu 80:

```bash
sudo lsof -iTCP:80 -sTCP:LISTEN
```

Jeśli inny program używa portu 80, skontaktuj się z administratorem — nie zatrzymuj przypadkowo innych usług.

### Komunikat o braku uprawnień do portu 80

Sprawdź, czy w pliku usługi znajduje się linia:

```ini
AmbientCapabilities=CAP_NET_BIND_SERVICE
```

Jeśli jej brakuje, dodaj ją przed `ExecStart=` i ponownie wykonaj:

```bash
sudo systemctl daemon-reload
sudo systemctl restart system-spisu-szkolen
```

---

## 11. Awaryjne cofnięcie aktualizacji

Wykonuj tylko wtedy, gdy nowa wersja nie działa poprawnie.

### 11.1. Zatrzymaj program

```bash
sudo systemctl stop system-spisu-szkolen
```

### 11.2. Przywróć poprzedni plik usługi

Podstaw oznaczenie kopii z kroku 4.4:

```bash
sudo cp -a /etc/systemd/system/system-spisu-szkolen.service.kopia-DATA /etc/systemd/system/system-spisu-szkolen.service
sudo systemctl daemon-reload
```

### 11.3. Przywróć poprzedni kod programu

Podstaw numer commit-a zapisany w kroku 2:

```bash
cd /opt/system-spisu-szkolen
git checkout OLD-COMMIT
```

Przykład:

```bash
git checkout 92d4b58
```

> To polecenie przełączy serwer na poprzedni kod. Nie usuwa bazy danych.

### 11.4. Uruchom program

```bash
sudo systemctl start system-spisu-szkolen
sudo systemctl status system-spisu-szkolen --no-pager
```

### 11.5. Przywrócenie najnowszej wersji po awaryjnym cofnięciu

Gdy problem zostanie rozwiązony, wróć do najnowszej wersji kodu:

```bash
cd /opt/system-spisu-szkolen
git checkout main
git pull --ff-only origin main
```

Następnie **powtórz krok 6** — skopiuj nowy plik usługi do `/etc/systemd/system`, ustaw w nim poprawny `User=` i zapisz plik. Na koniec:

```bash
sudo systemctl daemon-reload
sudo systemctl restart system-spisu-szkolen
sudo systemctl status system-spisu-szkolen --no-pager
```

---

## 12. Najważniejsze zasady

- zawsze wykonuj kopię bazy przed aktualizacją;
- nie usuwaj `karta-szkolen.db`;
- nie używaj `git clean` ani `git reset --hard`;
- po aktualizacji sprawdź, czy usługa ma status `active (running)`;
- nowy adres to `http://adres-serwera`, bez `:3000`;
- jeśli coś jest niejasne, zachowaj komunikaty błędów i skontaktuj się z administratorem.
