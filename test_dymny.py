#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test dymny prototypu „System Spisu Szkoleń" — uruchamiaj przy działającym serwerze.

    python3 test_dymny.py                      # serwer na porcie 3000
    PORT=3111 python3 test_dymny.py            # inny port

Test zakłada świeżą bazę (usuń plik bazy i zrestartuj serwer przed uruchomieniem).
"""

import http.client
import os
import re
import sys
import urllib.parse

HOST, PORT = "127.0.0.1", int(os.environ.get("PORT", "3000"))
FAILED = []
PASSED = 0


def check(name, cond, extra=""):
    global PASSED
    if cond:
        PASSED += 1
        print(f"  OK   {name}")
    else:
        FAILED.append(name)
        print(f"  BŁĄD {name} {extra}")


class Client:
    def __init__(self):
        self.cookie = None

    def request(self, method, path, data=None, follow=True):
        con = http.client.HTTPConnection(HOST, PORT, timeout=10)
        headers = {}
        if self.cookie:
            headers["Cookie"] = self.cookie
        body = None
        if data is not None:
            body = urllib.parse.urlencode(data)
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        con.request(method, path, body, headers)
        resp = con.getresponse()
        raw = resp.read().decode("utf-8", "replace")
        set_cookie = resp.getheader("Set-Cookie")
        if set_cookie:
            self.cookie = set_cookie.split(";")[0]
        status, loc = resp.status, resp.getheader("Location")
        con.close()
        if follow and status in (301, 302, 303) and loc:
            return self.request("GET", loc, None, True)
        return status, loc, raw

    def csrf(self, html):
        m = re.search(r'name="csrf" value="([^"]+)"', html)
        return m.group(1) if m else ""

    def login(self, login, haslo):
        st, loc, html = self.request("POST", "/login", {"login": login, "haslo": haslo}, follow=False)
        if st == 303 and loc == "/login":
            return None
        return loc


def main():
    print("== dostęp bez logowania ==")
    c = Client()
    st, loc, _ = c.request("GET", "/karta", follow=False)
    check("niezalogowany /karta → /login", (st, loc) == (303, "/login"), (st, loc))
    st, loc, _ = c.request("GET", "/admin/uzytkownicy", follow=False)
    check("niezalogowany /admin → /login", (st, loc) == (303, "/login"), (st, loc))
    st, loc, html = c.request("GET", "/login")
    check("strona logowania", st == 200 and "Zaloguj się" in html)

    print("== konto startowe administratora i tworzenie kont ==")
    ad = Client()
    check("admin logowanie → panel użytkowników", ad.login("admin", "admin123") == "/admin/uzytkownicy")
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    check("świeża baza: tylko konto admin", "Administrator Systemu" in html
          and "jan.kowalski" not in html and "anna.nowak" not in html)
    csrf = ad.csrf(html)
    ad.request("POST", "/admin/uzytkownicy/nowy",
               {"csrf": csrf, "login": "jan.kowalski", "nazwa": "Jan Kowalski",
                "haslo": "user123", "rola": "user"})
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    csrf = ad.csrf(html)
    ad.request("POST", "/admin/uzytkownicy/nowy",
               {"csrf": csrf, "login": "anna.nowak", "nazwa": "Anna Nowak",
                "haslo": "user123", "rola": "user"})
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    check("admin utworzył konta pracowników", "jan.kowalski" in html and "anna.nowak" in html)

    print("== użytkownik: logowanie i karta ==")
    u = Client()
    st, loc, html = u.request("POST", "/login", {"login": "jan.kowalski", "haslo": "zle"}, follow=False)
    check("złe hasło odrzucone", st == 200 and "Nieprawidłowy login lub hasło" in html)
    loc = u.login("jan.kowalski", "user123")
    check("logowanie → /karta", loc == "/karta", loc)
    st, loc, html = u.request("GET", "/")
    check("strona główna użytkownika to karta", "/karta" in (loc or "") or "Karta szkoleń" in html)
    check("karta: tytuł", "<h1>KARTA SZKOLEŃ</h1>" in html)
    check("karta: imię i nazwisko + nazwa wyświetlana", "Imię i nazwisko" in html and "Jan Kowalski" in html)
    for header in ("L.P", "Data", "Temat szkolenia", "Uwagi szkolenie zewnętrzne/wewnętrzne"):
        check(f"karta: nagłówek „{header}”", header in html)
    check("karta: brak przycisków admina", "Edytuj" not in html and "Usuń" not in html)
    st, _, _ = u.request("GET", "/admin/uzytkownicy", follow=False)
    check("użytkownik nie wejdzie do panelu (403)", st == 403, st)

    print("== zapis rekordów ==")
    csrf = u.csrf(html)
    st, loc, html = u.request("POST", "/karta/dodaj",
                              {"csrf": csrf, "data": "12.03.2026", "temat": "BHP podstawowe",
                               "uwagi": "wewnętrzne"}, follow=False)
    check("zapis rekordu → przekierowanie", st == 303 and "ok=zapisano" in (loc or ""), (st, loc))
    st, loc, html = u.request("GET", "/karta")
    check("rekord widoczny", "BHP podstawowe" in html and "12.03.2026" in html)
    check("LP = 1", re.search(r'<td class="center">1</td>', html) is not None)
    check("przycisk OCENA podświetlony", 'class="btn small next"' in html)

    csrf = u.csrf(html)
    u.request("POST", "/karta/dodaj",
              {"csrf": csrf, "data": "2026-04-01", "temat": "Ochrona danych",
               "uwagi": "zewnętrzne"})
    st, loc, html = u.request("GET", "/karta")
    check("data z kalendarza znormalizowana", "01.04.2026" in html)
    check("LP = 2", re.search(r'<td class="center">2</td>', html) is not None)

    csrf = u.csrf(html)
    st, loc, html = u.request("POST", "/karta/dodaj",
                              {"csrf": csrf, "data": "31-31-2026", "temat": "X", "uwagi": ""})
    check("błędna data odrzucona", "Podaj datę szkolenia" in html)
    st, loc, html = u.request("POST", "/karta/dodaj", {"data": "01.01.2026", "temat": "Bez CSRF"})
    check("brak tokenu CSRF → 403", st == 403, st)

    print("== ocena ==")
    st, _, html = u.request("GET", "/karta")
    row = next(c for c in html.split("<tr>") if "Ochrona danych" in c)
    tid = re.search(r'/ocena/(\d+)', row).group(1)
    st, loc, html = u.request("GET", f"/ocena/{tid}")
    check("ocena: nagłówek", "KRYTERIA OCENY SKUTECZNOŚCI SZKOLEŃ ZEWNĘTRZNYCH" in html)
    check("ocena: odstęp 25 mm", "gap-ocena" in html and ".gap-ocena { height:25mm; }" in html)
    for kryt in ("Przydatność na stanowisku pracy", "Zdobycie nowej wiedzy",
                 "Uzyskanie nowych umiejętności", "Merytoryczna ocena szkolenia",
                 "Ocena łączna", "Ocena max"):
        check(f"ocena: „{kryt}”", kryt in html)
    check("ocena: pola wstępnie wypełnione", 'value="Ochrona danych"' in html and 'value="01.04.2026"' in html)
    check("ocena: ocena max = 20", ">20<" in html)
    check("ocena: nota pod tabelą", "Oceny szkolenia dokonuje uczestnik szkolenia zewnętrznego" in html)
    check("ocena: miejsce na podpis", "Data i podpis" in html and "dotted" in html)

    csrf = u.csrf(html)
    st, loc, html = u.request("POST", f"/ocena/{tid}", {"csrf": csrf, "c1": "5", "c2": "4"})
    check("ocena: brak kryteriów → komunikat", "Zaznacz ocenę" in html)

    st, loc, html = u.request("POST", f"/ocena/{tid}",
                              {"csrf": csrf, "c1": "5", "c2": "4", "c3": "3", "c4": "5",
                               "temat": "Ochrona danych", "data": "01.04.2026",
                               "podpis": "Jan Kowalski"})
    check("ocena zapisana", "Ocena została zapisana" in html)
    check("suma = 17", 'id="suma">17<' in html, html[html.find("suma"):][:80])
    check("ocena zablokowana po zapisie", "Drukuj ocenę" in html and 'name="c1"' not in html)
    st, _, _ = u.request("POST", f"/ocena/{tid}", {"csrf": csrf, "c1": "1", "c2": "1",
                                                   "c3": "1", "c4": "1"})
    check("ponowny zapis oceny przez użytkownika → 403", st == 403, st)
    st, _, html = u.request("GET", f"/druk/ocena/{tid}")
    check("wydruk oceny", st == 200 and "KRYTERIA OCENY" in html and "Jan Kowalski" in html)

    st, _, html = u.request("GET", "/karta")
    check("karta: przycisk OCENA już niepodświetlony", "OCENA ✓ 17/20" in html)
    check("karta: nadal brak edycji/usuwania", "Edytuj" not in html)

    print("== hasło użytkownika ==")
    st, _, html = u.request("GET", "/haslo")
    csrf = u.csrf(html)
    st, _, html = u.request("POST", "/haslo", {"csrf": csrf, "stare": "zle", "nowe": "nowe123",
                                               "powtorz": "nowe123"})
    check("złe obecne hasło", "Obecne hasło jest nieprawidłowe" in html)
    st, _, html = u.request("POST", "/haslo", {"csrf": csrf, "stare": "user123", "nowe": "nowe123",
                                               "powtorz": "inne"})
    check("hasła nieidentyczne", "nie są identyczne" in html)
    st, loc, html = u.request("POST", "/haslo", {"csrf": csrf, "stare": "user123", "nowe": "nowe123",
                                                 "powtorz": "nowe123"}, follow=False)
    check("zmiana hasła", st == 303 and "ok=haslo" in (loc or ""))
    c2 = Client()
    check("stare hasło nie działa", c2.login("jan.kowalski", "user123") is None)
    check("nowe hasło działa", c2.login("jan.kowalski", "nowe123") == "/karta")

    print("== drugi użytkownik ==")
    a = Client()
    check("anna logowanie", a.login("anna.nowak", "user123") == "/karta")
    st, _, html = a.request("GET", "/karta")
    check("anna nie widzi szkoleń Jana", "BHP podstawowe" not in html)
    st, _, _ = a.request("GET", f"/ocena/{tid}", follow=False)
    check("anna nie otworzy cudzej oceny (403)", st == 403, st)
    csrf = a.csrf(html)
    a.request("POST", "/karta/dodaj", {"csrf": csrf, "data": "05.05.2026",
                                       "temat": "Szkolenie Anny", "uwagi": "zewnętrzne"})
    st, _, html = a.request("GET", "/karta")
    check("anna: LP = 1 (numeracja własna)", re.search(r'<td class="center">1</td>', html) is not None)

    print("== administrator ==")
    ad = Client()
    check("admin logowanie → panel użytkowników", ad.login("admin", "admin123") == "/admin/uzytkownicy")
    st, _, html = ad.request("GET", "/")
    check("strona główna admina to panel", "Panel użytkowników" in html)
    check("panel: lista kont", "jan.kowalski" in html and "anna.nowak" in html)

    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", "/admin/uzytkownicy/nowy",
                               {"csrf": csrf, "login": "test.osoba", "nazwa": "Test Osoba",
                                "haslo": "abc123", "rola": "user"})
    check("tworzenie konta", "Konto zostało utworzone" in html and "Test Osoba" in html)
    t = Client()
    check("nowe konto działa", t.login("test.osoba", "abc123") == "/karta")

    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", "/admin/uzytkownicy/nowy",
                               {"csrf": csrf, "login": "TEST.OSOBA", "nazwa": "Duplikat",
                                "haslo": "abc123", "rola": "user"})
    check("duplikat loginu odrzucony", "jest już zajęty" in html)

    uid = re.search(r'/admin/uzytkownicy/(\d+)/edycja">Edytuj / hasło</a>\s*<form[^>]*action="/admin/uzytkownicy/(\d+)/usun"', html)
    st, _, html = ad.request("GET", "/admin/uzytkownicy/2/edycja")
    check("formularz edycji konta", st == 200 and "Nowe hasło" in html)
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", "/admin/uzytkownicy/2/edycja",
                               {"csrf": csrf, "login": "jan.kowalski", "nazwa": "Jan Kowalski",
                                "rola": "user", "aktywne": "1", "haslo": "ustawione1"})
    check("admin ustawił hasło", "Zmiany zostały zapisane" in html)
    c3 = Client()
    check("hasło od admina działa", c3.login("jan.kowalski", "ustawione1") == "/karta")

    print("== panel szkoleń admina ==")
    st, _, html = ad.request("GET", "/admin/szkolenia")
    check("wszystkie szkolenia", "BHP podstawowe" in html and "Szkolenie Anny" in html)
    check("kolumny: konto i nazwa wyświetlana", "Konto (login)" in html and "Nazwa wyświetlana" in html)
    st, _, html = ad.request("GET", "/admin/szkolenia?konto=jan")
    check("filtr po koncie", "BHP podstawowe" in html and "Szkolenie Anny" not in html)
    st, _, html = ad.request("GET", "/admin/szkolenia?nazwa=nowak")
    check("filtr po nazwie wyświetlanej", "Szkolenie Anny" in html and "BHP podstawowe" not in html)

    print("== admin dodaje szkolenie za użytkownika ==")
    st, _, html = ad.request("GET", "/admin/szkolenia")
    check("formularz dodawania szkolenia", "Dodaj szkolenie dla użytkownika" in html
          and 'name="user_id"' in html)
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", "/admin/szkolenia/nowe",
                               {"csrf": csrf, "user_id": "3", "data": "10.06.2026",
                                "temat": "Szkolenie dodane przez admina", "uwagi": "zewnętrzne"})
    check("admin dodaje szkolenie", "Szkolenie zostało dodane" in html)
    st, _, html = a.request("GET", "/karta")
    check("szkolenie od admina jest w karcie Anny", "Szkolenie dodane przez admina" in html)
    check("LP Anny = 2 (numeracja własna)", re.search(r'<td class="center">2</td>', html) is not None)
    st, _, html = a.request("GET", "/karta")
    csrf_a = a.csrf(html)
    st, _, _ = a.request("POST", "/admin/szkolenia/nowe",
                         {"csrf": csrf_a, "user_id": "2", "data": "11.06.2026",
                          "temat": "Nieuprawnione", "uwagi": ""})
    check("użytkownik nie może dodać szkolenia innemu (403)", st == 403, st)
    st, loc, html = ad.request("POST", "/admin/szkolenia/nowe",
                               {"csrf": csrf, "user_id": "3", "data": "31-31-2026",
                                "temat": "Błędna data", "uwagi": ""})
    check("admin: błędna data odrzucona", "Podaj datę szkolenia" in html)
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    check("link „Dodaj szkolenie” przy koncie", "Dodaj szkolenie" in html
          and "/admin/szkolenia?dodaj=" in html)
    st, _, html = ad.request("GET", "/admin/szkolenia?dodaj=3")
    check("lista użytkowników zaznacza wybrane konto",
          re.search(r'<option value="3" selected>', html) is not None)

    tid1 = re.search(r'/ocena/(\d+)">OCENA</a>', html)
    st, _, html = ad.request("GET", "/admin/szkolenia?konto=jan")
    first_id = re.search(r'/admin/szkolenia/(\d+)/edycja', html).group(1)
    st, _, html = ad.request("GET", f"/admin/szkolenia/{first_id}/edycja")
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", f"/admin/szkolenia/{first_id}/edycja",
                               {"csrf": csrf, "data": "13.03.2026", "temat": "BHP podstawowe (poprawione)",
                                "uwagi": "wewnętrzne"})
    check("admin edytuje szkolenie", "Zmiany zostały zapisane" in html)
    st, _, html = c3.request("GET", "/karta")
    check("użytkownik widzi poprawkę", "BHP podstawowe (poprawione)" in html and "13.03.2026" in html)

    st, _, html = ad.request("GET", f"/ocena/{tid}")
    check("admin może otworzyć ocenę", st == 200)
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", f"/ocena/{tid}", {"csrf": csrf, "c1": "1", "c2": "1",
                                                         "c3": "1", "c4": "1", "temat": "Ochrona danych",
                                                         "data": "01.04.2026", "podpis": ""})
    check("admin może poprawić ocenę", "Ocena została zapisana" in html and 'id="suma">4<' in html)

    st, _, html = ad.request("GET", "/admin/szkolenia?konto=jan")
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", f"/admin/szkolenia/{first_id}/usun", {"csrf": csrf})
    check("admin usuwa szkolenie", "Rekord został usunięty" in html and "BHP podstawowe" not in html)

    st, _, html = c3.request("GET", "/karta")
    c3.request("POST", "/karta/dodaj", {"csrf": c3.csrf(html), "data": "02.06.2026",
                                        "temat": "Szkolenie po usunięciu", "uwagi": ""})
    st, _, html = c3.request("GET", "/karta")
    check("numeracja L.P. nie cofa się po usunięciu (LP = 3)",
          re.search(r'<td class="center">3</td>', html) is not None
          and re.search(r'<td class="center">1</td>', html) is None)

    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", "/admin/uzytkownicy/1/usun", {"csrf": csrf})
    check("admin nie usunie siebie", "Nie możesz usunąć własnego konta" in html)
    st, loc, html = ad.request("POST", "/admin/uzytkownicy/4/edycja",
                               {"csrf": csrf, "login": "test.osoba", "nazwa": "Test Osoba",
                                "rola": "admin", "aktywne": "1", "haslo": ""})
    check("awans na admina", "Zmiany zostały zapisane" in html)
    check("nowy admin loguje się do panelu", Client().login("test.osoba", "abc123") == "/admin/uzytkownicy")

    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    csrf = ad.csrf(html)
    st, loc, html = ad.request("POST", "/admin/uzytkownicy/4/edycja",
                               {"csrf": csrf, "login": "test.osoba", "nazwa": "Test Osoba",
                                "rola": "user", "aktywne": "0", "haslo": ""})
    check("dezaktywacja konta", "Zmiany zostały zapisane" in html)
    check("nieaktywne konto nie loguje się", Client().login("test.osoba", "abc123") is None)

    st, _, html = ad.request("GET", "/druk/karta?konto=3")
    check("admin drukuje cudzą kartę", st == 200 and "Anna Nowak" in html)
    st, _, _ = c3.request("GET", "/druk/karta?konto=3", follow=False)
    check("użytkownik nie wydrukuje cudzej karty (403)", st == 403, st)

    print("== wylogowanie ==")
    st, _, html = u.request("GET", "/karta")
    st, loc, _ = u.request("POST", "/wyloguj", {"csrf": u.csrf(html)}, follow=False)
    check("wylogowanie → /login", st == 303 and loc == "/login", (st, loc))
    st, loc, _ = u.request("GET", "/karta", follow=False)
    check("po wylogowaniu brak dostępu", (st, loc) == (303, "/login"), (st, loc))

    print()
    print(f"Wynik: {PASSED} testów OK, {len(FAILED)} błędów")
    if FAILED:
        for f in FAILED:
            print("  - " + f)
        sys.exit(1)


if __name__ == "__main__":
    main()
