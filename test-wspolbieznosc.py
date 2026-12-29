#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Test obciążeniowy: wielu pracowników zapisuje szkolenia w tym samym czasie.

Uruchamiaj przy działającym serwerze testowym (świeża baza!), np.:
    KARTA_DB=.../test-linux.db PORT=3111 HOST=0.0.0.0 ./start-linux.sh
    PORT=3111 python3 test-wspolbieznosc.py
"""

import http.client
import os
import re
import threading
import urllib.parse

HOST, PORT = "127.0.0.1", int(os.environ.get("PORT", "80"))
USERS = [f"prac{i:02d}" for i in range(1, 13)]
WRITES_PER_USER = 5


class Client:
    def __init__(self):
        self.cookie = None

    def request(self, method, path, data=None, follow=True):
        con = http.client.HTTPConnection(HOST, PORT, timeout=20)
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


def main():
    ad = Client()
    ad.request("POST", "/login", {"login": "admin", "haslo": "admin123"}, follow=False)
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    for u in USERS:
        ad.request("POST", "/admin/uzytkownicy/nowy",
                   {"csrf": ad.csrf(html), "login": u, "nazwa": f"Pracownik {u}",
                    "haslo": "user123", "rola": "user"})

    clients = {}
    for u in USERS:
        c = Client()
        st, loc, _ = c.request("POST", "/login", {"login": u, "haslo": "user123"}, follow=False)
        if st != 303:
            print(f"BŁĄD logowania {u}: {st} {loc}")
            return 1
        st, _, html = c.request("GET", "/karta")
        clients[u] = (c, c.csrf(html))

    start = threading.Barrier(len(USERS) * WRITES_PER_USER)
    results = []
    lock = threading.Lock()

    def zapisz(u, i):
        c, token = clients[u]
        try:
            start.wait()
            st, loc, raw = c.request("POST", "/karta/dodaj",
                                     {"csrf": token, "data": "01.02.2026",
                                      "temat": f"Szkolenie {u} #{i}", "uwagi": "Wewnętrzne"},
                                     follow=False)
            result = (u, i, st, loc, raw)
        except Exception as exc:
            result = (u, i, 0, "", f"EXCEPTION: {type(exc).__name__}: {exc}")
        with lock:
            results.append(result)

    threads = [threading.Thread(target=zapisz, args=(u, i))
               for u in USERS for i in range(1, WRITES_PER_USER + 1)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    expected = len(USERS) * WRITES_PER_USER
    ok = sum(1 for r in results if r[2] == 303 and "ok=zapisano" in (r[3] or ""))
    bledy = [r for r in results if r[2] == 0 or r[2] >= 500 or "locked" in r[4].lower()]
    print(f"Zapisy równoczesne: {expected} oczekiwanych, {len(results)} odpowiedzi, "
          f"{ok} zakończonych powodzeniem, {len(bledy)} błędów serwera/bazy")

    problemy = []
    for u in USERS:
        c, _ = clients[u]
        st, _, html = c.request("GET", "/karta")
        lps = [int(x) for x in re.findall(r'<td class="center">(\d+)</td>', html)]
        if st != 200 or sorted(lps) != list(range(1, WRITES_PER_USER + 1)):
            problemy.append((u, st, lps))
    if problemy:
        print("BŁĄD numeracji/zapisu:", problemy)
    else:
        print(f"OK   każdy z {len(USERS)} pracowników ma {WRITES_PER_USER} rekordów "
              f"z numeracją 1..{WRITES_PER_USER} bez duplikatów")

    print("== ochrona ostatniego administratora ==")
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    ad.request("POST", "/admin/uzytkownicy/nowy",
               {"csrf": ad.csrf(html), "login": "admin_race_b", "nazwa": "Admin Race B",
                "haslo": "admin123", "rola": "admin"})
    st, _, html = ad.request("GET", "/admin/uzytkownicy")
    uid_b = int(re.search(r'admin_race_b.*?/admin/uzytkownicy/(\d+)/edycja', html, re.S).group(1))
    b = Client()
    b.request("POST", "/login", {"login": "admin_race_b", "haslo": "admin123"}, follow=False)
    _, _, html_ad = ad.request("GET", "/admin/uzytkownicy/1/edycja")
    _, _, html_b = b.request("GET", f"/admin/uzytkownicy/{uid_b}/edycja")

    race_start = threading.Barrier(2)
    race_results = []
    race_lock = threading.Lock()

    def demote(client, uid, token):
        try:
            race_start.wait()
            st, loc, raw = client.request(
                "POST", f"/admin/uzytkownicy/{uid}/edycja",
                {"csrf": token, "login": "admin" if uid == 1 else "admin_race_b",
                 "nazwa": "Administrator Systemu" if uid == 1 else "Admin Race B",
                 "rola": "user", "aktywne": "1", "haslo": ""}, follow=False)
            result = (uid, st, loc, raw)
        except Exception as exc:
            result = (uid, 0, "", f"EXCEPTION: {type(exc).__name__}: {exc}")
        with race_lock:
            race_results.append(result)

    race_threads = [
        threading.Thread(target=demote, args=(ad, 1, ad.csrf(html_ad))),
        threading.Thread(target=demote, args=(b, uid_b, b.csrf(html_b))),
    ]
    for t in race_threads:
        t.start()
    for t in race_threads:
        t.join()

    active_admins_left = sum(
        1 for c in (ad, b) if c.request("GET", "/admin/uzytkownicy", follow=False)[0] == 200)
    print(f"Aktywni administratorzy po równoczesnej demizacji: {active_admins_left}")
    if active_admins_left != 1:
        problemy.append(("last-admin race", active_admins_left, race_results))

    return 0 if len(results) == expected and ok == expected and not bledy and not problemy else 1


if __name__ == "__main__":
    raise SystemExit(main())
