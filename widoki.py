# -*- coding: utf-8 -*-
"""Warstwa widoków (HTML + CSS) prototypu „Karta Szkoleń"."""

import html
import urllib.parse
from datetime import datetime
from pathlib import Path

esc = html.escape

CRITERIA = [
    "Przydatność na stanowisku pracy",
    "Zdobycie nowej wiedzy",
    "Uzyskanie nowych umiejętności",
    "Merytoryczna ocena szkolenia",
]
MAX_SCORE = 20
TRAINING_TYPES = (
    "Wewnętrzne",
    "Zewnętrzne",
)
NOTE = ("Oceny szkolenia dokonuje uczestnik szkolenia zewnętrznego "
        "organizowanego w innych jednostkach organizacyjnych.")

CSS = """
:root { --green:#2e7d32; --green-soft:#e8f5e9; --ink:#1a1a1a; --line:#c9c9c9; --bg:#f4f5f7; }
* { box-sizing:border-box; }
body { margin:0; font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
       background:var(--bg); color:var(--ink); }
a { color:#1565c0; }
.topbar { display:flex; align-items:center; gap:6px; padding:10px 18px; background:#263238;
          color:#fff; flex-wrap:wrap; }
.topbar a { color:#cfd8dc; text-decoration:none; padding:6px 10px; border-radius:6px; font-size:14px; }
.topbar a:hover { background:rgba(255,255,255,.14); color:#fff; }
.topbar .brand { font-weight:700; color:#fff; margin-right:10px; }
.topbar .spacer { flex:1; }
.topbar .who { font-size:14px; color:#eceff1; margin-right:8px; }
.badge { background:#455a64; border-radius:10px; padding:2px 8px; font-size:12px; }
.wrap { max-width:1440px; margin:22px auto; padding:0 16px 60px; }
.card { background:#fff; border:1px solid var(--line); border-radius:10px; padding:20px; margin-bottom:20px; }
h1 { font-size:22px; margin:0 0 16px; }
h2 { font-size:17px; margin:0 0 12px; }
table { border-collapse:collapse; width:100%; background:#fff; }
th,td { border:1px solid #8a8a8a; padding:6px 8px; text-align:left; vertical-align:middle; font-size:14px; }
th { background:#eef1f4; }
input[type=text], input[type=password], input[type=date], select {
  padding:6px 8px; border:1px solid #9aa; border-radius:5px; font-size:14px; width:100%; background:#fff; }
input[type=checkbox] { width:auto; }
input[name="data"], #t-data, #d-data, .doc-table input[type="date"] { text-align:center; }
input[name="data"]::placeholder, #t-data::placeholder, #d-data::placeholder { text-align:center; }
input.input-data { font-size:13px; padding:6px 5px; }
button, .btn { background:#1565c0; color:#fff; border:0; border-radius:6px; padding:8px 14px;
  font-size:14px; cursor:pointer; text-decoration:none; display:inline-block; }
button:hover, .btn:hover { filter:brightness(1.1); }
.btn.secondary, button.secondary { background:#607d8b; }
.btn.danger, button.danger { background:#c62828; }
.btn.small, button.small { padding:4px 9px; font-size:13px; }
.btn.next { background:var(--green); box-shadow:0 0 0 3px rgba(46,125,50,.28);
  animation:pulse 1.6s ease-in-out infinite; }
@keyframes pulse { 0%,100% { box-shadow:0 0 0 3px rgba(46,125,50,.28); }
                  50% { box-shadow:0 0 0 7px rgba(46,125,50,.10); } }
.msg { padding:10px 14px; border-radius:8px; margin-bottom:16px; font-size:14px; }
.msg.ok { background:var(--green-soft); border:1px solid var(--green); }
.msg.err { background:#ffebee; border:1px solid #c62828; }
form.inline { display:inline; }
label { display:block; font-size:13px; color:#455a64; margin-bottom:4px; }
.field { margin-bottom:12px; }
.grid2 { display:grid; grid-template-columns:repeat(auto-fit, minmax(260px, 1fr)); gap:12px; }
.grid3 { display:grid; grid-template-columns:repeat(auto-fit, minmax(180px, 1fr)); gap:12px; }
.user-filters { display:grid; grid-template-columns:repeat(auto-fit, minmax(320px, 1fr)); gap:12px; margin-bottom:12px; }
.user-filter-table table { margin-bottom:12px; }
.user-filter-table th, .user-filter-table td { padding:5px 7px; font-size:13px; }
.user-filter-table td.center { text-align:center; }
.user-filter-table input[type=checkbox] { width:auto; }
.user-filter-table tr.selected { background:var(--green-soft); }
.user-filter-table label { margin:0; color:var(--ink); cursor:pointer; }
.hint { font-size:13px; color:#546e7a; margin-top:4px; }
.actions { width:1%; white-space:nowrap; }
.actions .btn, .actions button { margin-right:4px; }
.calendar-field { position:relative; }
.calendar-field input[type="text"] { text-align:center; }
.calendar-hit { position:absolute; inset:0; width:100%; height:100%; padding:0; border:0; background:transparent; cursor:pointer; }
.calendar-field:focus-within { outline:2px solid #1565c0; outline-offset:2px; border-radius:5px; }
.calendar-popup { position:fixed; z-index:1000; width:min(280px, calc(100vw - 16px)); background:#fff; color:#1a1a1a;
  border:1px solid #9aa; border-radius:8px; box-shadow:0 8px 24px rgba(0,0,0,.18); padding:10px;
  font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif; }
.calendar-popup[hidden] { display:none; }
.cal-header { display:flex; align-items:center; justify-content:space-between; margin-bottom:8px; }
.cal-nav { width:28px; height:28px; padding:0; background:#eef1f4; color:#1a1a1a; border:1px solid #c9c9c9;
  border-radius:5px; cursor:pointer; font-size:18px; line-height:1; }
.cal-title { font-weight:600; font-size:14px; text-transform:capitalize; }
.cal-weekdays, .cal-days { display:grid; grid-template-columns:repeat(7, 1fr); gap:2px; }
.cal-weekdays div { text-align:center; font-size:11px; color:#546e7a; padding:4px 0; }
.cal-day { height:30px; padding:0; background:#fff; color:#1a1a1a; border:1px solid transparent;
  border-radius:5px; cursor:pointer; font-size:13px; }
.cal-day:hover { background:#e8f5e9; }
.cal-day.today { border-color:#2e7d32; }
.cal-day.selected { background:#2e7d32; color:#fff; font-weight:700; }
.cal-empty { height:30px; }
.cal-footer { display:flex; justify-content:space-between; margin-top:8px; padding-top:8px; border-top:1px solid #ddd; }
.cal-footer button { padding:5px 9px; font-size:12px; }
.checkbox-line { display:flex; align-items:center; gap:8px; min-height:32px; color:var(--ink); font-size:14px; }
.doc-table th.actions-col { width:1%; }
.login-box { max-width:380px; margin:60px auto; }

/* ---------- dokument (karta / ocena) ---------- */
.doc { background:#fff; width:100%; max-width:none; margin:0 auto; padding:16mm 15mm;
  box-shadow:0 2px 14px rgba(0,0,0,.16); font-family:"Times New Roman", Times, serif; color:#000; }
.doc h1 { text-align:center; font-size:19pt; margin:0 0 6mm; line-height:1.25; }
.doc h1.one-line { font-size:14pt; white-space:nowrap; }
.doc-meta { text-align:right; font-size:11pt; line-height:1.35; margin-bottom:4mm; }
.doc-meta input { display:block; width:100%; margin:0; padding:0; border:0; border-radius:0;
  background:transparent; color:#000; text-align:right; font:inherit; }
.doc-meta input:focus { outline:1px dotted #666; outline-offset:1px; }
.name-line { font-size:12pt; }
.tab { display:inline-block; width:10mm; }
.name-value { font-weight:bold; }
.gap { height:8mm; }
.gap-ocena { height:25mm; }
table.doc-table { width:100%; border-collapse:collapse; }
table.doc-table th, table.doc-table td { border:1px solid #000; padding:2.5mm 2mm; font-size:11pt; }
table.doc-table th { text-align:center; font-weight:bold; background:#f2f2f2; }
td.center { text-align:center; }
td.noborder, th.noborder { border:0; background:transparent; padding-left:3mm; }
table.doc-table td.noborder, table.doc-table th.noborder { border:0; background:transparent;
  padding-left:3mm; }
.doc-table select { padding:0; text-indent:0; height:32px; }
.frow { display:flex; align-items:flex-end; gap:6mm; margin-bottom:5mm; font-size:12pt; }
.frow .lbl { min-width:36mm; }
.frow input[name="data"] { text-align:left; }
.frow input[name="data"]::placeholder { text-align:left; }
.frow input { flex:1; border:0; border-bottom:1px solid #000; border-radius:0; padding:2px 4px;
  font-family:inherit; font-size:12pt; background:transparent; }
.fval { flex:1; border-bottom:1px solid #000; padding:2px 4px; min-height:22px; }
.scale { display:flex; gap:4px; justify-content:center; }
.scale button { width:34px; height:30px; border:1px solid #000; background:#fff; color:#000;
  border-radius:0; padding:0; font-size:12pt; font-family:inherit; }
.scale button.selected { background:var(--green); color:#fff; font-weight:bold;
  -webkit-print-color-adjust:exact; print-color-adjust:exact; }
.scale button:disabled { opacity:1; cursor:default; }
.total { font-size:13pt; font-weight:bold; text-align:center; }
.note { font-size:11pt; line-height:1.4; }
.sig { text-align:right; font-size:11pt; margin-top:6mm; }
.dotted { display:inline-block; min-width:62mm; border-bottom:1px dotted #000; text-align:center;
  padding:0 4px; min-height:22px; }
.dotted input { border:0; width:100%; font-family:inherit; font-size:11pt; background:transparent;
  text-align:center; padding:2px; }
.doc-actions { width:100%; max-width:1440px; margin:14px auto 0; display:flex; gap:8px; justify-content:flex-end;
  flex-wrap:wrap; }

@media print {
  /* margines strony 0 = przeglądarka nie dodaje nagłówków i stopek (data, URL, tytuł);
     właściwy margines 12 mm jest wewnątrz dokumentu, po prawej dodatkowe 3 mm zapasu,
     żeby prawa krawędź tabeli nie wypadła na granicy obszaru druku */
  @page { size:A4; margin:0; }
  body { background:#fff; }
  .no-print, .topbar { display:none !important; }
  .calendar-popup { display:none !important; }
  .wrap { max-width:none; margin:0; padding:0; }
  .doc { width:auto; max-width:none; padding:12mm 15mm 12mm 12mm; box-shadow:none; }
  table.doc-table { width:100%; }
  table.doc-table th { background:#f2f2f2 !important; -webkit-print-color-adjust:exact;
    print-color-adjust:exact; }
}
"""

CALENDAR_JS = "<script>\n" + Path(__file__).with_name("kalendarz.js").read_text(encoding="utf-8") + "\n</script>"


# --------------------------------------------------------------------------- #
#  układ
# --------------------------------------------------------------------------- #
def layout(title, user, body, csrf="", flash=None):
    flash_html = ""
    if flash:
        kind, text = flash
        flash_html = f'<div class="msg {esc(kind)}">{esc(text)}</div>'
    nav = ""
    if user:
        admin = user["role"] == "admin"
        links = []
        if not user["hide_karta"]:
            links.append('<a href="/karta">Karta szkoleń</a>')
        if admin:
            links.append('<a href="/admin/uzytkownicy">Użytkownicy</a>')
            links.append('<a href="/admin/szkolenia">Szkolenia</a>')
        links.append('<a href="/haslo">Zmień hasło</a>')
        rola = "administrator" if admin else "użytkownik"
        nav = f"""<div class="topbar no-print">
  <span class="brand">System Spisu Szkoleń</span>{''.join(links)}
  <span class="spacer"></span>
  <span class="who">{esc(user['display_name'])} <span class="badge">{rola}</span></span>
  <form class="inline" method="post" action="/wyloguj">
    <input type="hidden" name="csrf" value="{esc(csrf)}">
    <button class="btn small secondary" type="submit">Wyloguj</button>
  </form>
</div>"""
    return f"""<!DOCTYPE html>
<html lang="pl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} — System Spisu Szkoleń</title>
<style>{CSS}</style>
</head>
<body>
{nav}
<div class="wrap">
{flash_html}
{body}
</div>
{CALENDAR_JS}
</body>
</html>"""


def error_page(code, message, user=None, csrf=""):
    body = f"""<div class="card">
  <h1>Błąd {code}</h1>
  <p>{esc(message)}</p>
  <p><a class="btn" href="/">Wróć na stronę główną</a></p>
</div>"""
    return layout(f"Błąd {code}", user, body, csrf)


def login_page(error=None):
    err = f'<div class="msg err">{esc(error)}</div>' if error else ""
    body = f"""<div class="login-box card">
  <h1 style="text-align:center">System Spisu Szkoleń</h1>
  {err}
  <form method="post" action="/login">
    <div class="field">
      <label for="login">Login</label>
      <input type="text" id="login" name="login" autocomplete="username" autofocus required>
    </div>
    <div class="field">
      <label for="haslo">Hasło</label>
      <input type="password" id="haslo" name="haslo" autocomplete="current-password" required>
    </div>
    <button type="submit" style="width:100%">Zaloguj się</button>
  </form>
</div>"""
    return layout("Logowanie", None, body)


def no_karta_page(user, csrf=""):
    body = """<div class="card">
  <h1>Karta szkoleń jest niedostępna</h1>
  <p>Twoje konto nie ma przypisanej karty szkoleń. Skontaktuj się z administratorem.</p>
</div>"""
    return layout("Karta szkoleń niedostępna", user, body, csrf)


# --------------------------------------------------------------------------- #
#  Karta Szkoleń
# --------------------------------------------------------------------------- #
def _karta_rows_html(rows, is_admin, csrf, show_actions=True):
    out = []
    for r in rows:
        action_cell = ""
        if show_actions:
            if r["eval_total"] is None:
                ocena = f'<a class="btn small next" href="/ocena/{r["id"]}" title="Następny krok">OCENA</a>'
            else:
                ocena = (f'<a class="btn small secondary" href="/ocena/{r["id"]}">'
                         f'OCENA ✓ {r["eval_total"]}/{MAX_SCORE}</a>')
            admin_bits = ""
            if is_admin:
                admin_bits = (
                    f'<a class="btn small secondary" href="/admin/szkolenia/{r["id"]}/edycja?powrot=%2Fkarta">Edytuj</a>'
                    f'<form class="inline" method="post" action="/admin/szkolenia/{r["id"]}/usun" '
                    f'onsubmit="return confirm(\'Usunąć to szkolenie razem z oceną?\')">'
                    f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
                    f'<input type="hidden" name="powrot" value="karta">'
                    f'<button class="btn small danger" type="submit">Usuń</button></form>'
                )
            action_cell = f'<td class="noborder no-print actions">{ocena}{admin_bits}</td>'
        out.append(f"""<tr>
  <td class="center">{r['lp']}</td>
  <td class="center">{esc(r['date'])}</td>
  <td>{esc(r['topic'])}</td>
  <td>{esc(r['remarks'])}</td>
  {action_cell}
</tr>""")
    return "\n".join(out)


def _remarks_select(field_id, current="", form_attr="", required=True):
    current = (current or "").strip()
    legacy = {
        "wewnętrzne": "Wewnętrzne",
        "wewnetrzne": "Wewnętrzne",
        "szkolenie wewnętrzne": "Wewnętrzne",
        "zewnętrzne": "Zewnętrzne",
        "zewnetrzne": "Zewnętrzne",
        "szkolenie zewnętrzne": "Zewnętrzne",
    }
    selected_value = legacy.get(current.casefold(), current)
    options = []
    if not selected_value:
        options.append('<option value="">Wybierz...</option>')
    for value in TRAINING_TYPES:
        selected = " selected" if selected_value == value else ""
        options.append(f'<option value="{esc(value)}"{selected}>{esc(value)}</option>')
    if selected_value and selected_value not in TRAINING_TYPES:
        options.append(f'<option value="{esc(selected_value)}" selected>{esc(selected_value)}</option>')
    attrs = f' id="{field_id}" name="uwagi"'
    if form_attr:
        attrs += f' form="{form_attr}"'
    if required:
        attrs += " required"
    return f'<select{attrs}>{"".join(options)}</select>'


def _calendar_field(field_id, target_id, title="Wybierz datę z kalendarza"):
    today = datetime.now().strftime("%d.%m.%Y")
    return f"""<div class="calendar-field">
  <input type="text" id="{field_id}-display" placeholder="{today}" readonly tabindex="-1" aria-hidden="true">
  <input type="hidden" id="{field_id}" data-target="{target_id}" value="">
  <button type="button" class="calendar-hit" data-calendar="{field_id}" data-label="{esc(title)}"
          onclick="otworzKalendarz(event, '{field_id}')" title="{esc(title)}"
          aria-label="{esc(title)}" aria-haspopup="dialog" aria-expanded="false" aria-controls="{field_id}-popup"></button>
  <div class="calendar-popup" id="{field_id}-popup" role="dialog" aria-label="Wybierz datę" hidden></div>
</div>"""


def _karta_table(rows, is_admin, csrf, next_lp=None, show_actions=True):
    """Tabela karty. Gdy next_lp nie jest None — doklejany jest wiersz do wpisania."""
    input_row = ""
    action_th = '<th class="noborder no-print actions-col" aria-label="Akcje"></th>' if show_actions else ""
    if next_lp is not None:
        input_row = f"""<tr class="no-print">
  <td class="center"><input type="text" value="{next_lp}" readonly tabindex="-1"
      style="text-align:center;background:#f5f5f5;width:100%"></td>
  <td>
    <input type="text" id="pole-daty" name="data" form="form-dodaj" placeholder="DD.MM.RRRR"
           class="input-data" autocomplete="off">
    <div style="margin-top:4px">
      {_calendar_field('kalendarz', 'pole-daty')}
    </div>
  </td>
  <td><input type="text" name="temat" form="form-dodaj" placeholder="Temat szkolenia"></td>
  <td>{_remarks_select('uwagi-karta', form_attr='form-dodaj')}</td>
  {action_th and '<td class="noborder"></td>'}
</tr>
<tr class="no-print">
  <td colspan="4" style="border:0;text-align:right">
    <button type="submit" form="form-dodaj">Zapisz</button>
  </td>
  {action_th and '<td class="noborder"></td>'}
</tr>"""
    return f"""<table class="doc-table">
  <thead>
    <tr>
      <th style="width:14mm">Lp.</th>
      <th style="width:36mm">Data</th>
      <th>Temat szkolenia</th>
      <th style="width:56mm">Uwagi szkolenie zewnętrzne/wewnętrzne</th>
      {action_th}
    </tr>
  </thead>
  <tbody>
{_karta_rows_html(rows, is_admin, csrf, show_actions)}
{input_row}
  </tbody>
</table>"""


def _doc_header(name_display):
    return f"""<h1>KARTA SZKOLEŃ</h1>
<div class="name-line">Imię i nazwisko<span class="tab"></span><span class="name-value">{esc(name_display)}</span></div>
<div class="gap"></div>"""


def _doc_meta(code, issue_line):
    return (f'<div class="doc-meta">'
            f'<input type="text" aria-label="Numer dokumentu" value="{esc(code)}">'
            f'<input type="text" aria-label="Data wydania" value="{esc(issue_line)}">'
            f'</div>')


def karta_page(user, rows, next_lp, csrf, flash=None):
    is_admin = user["role"] == "admin"
    body = f"""<form id="form-dodaj" method="post" action="/karta/dodaj">
  <input type="hidden" name="csrf" value="{esc(csrf)}">
</form>
<div class="doc">
{_doc_header(user['display_name'])}
{_karta_table(rows, is_admin, csrf, next_lp)}
</div>
<div class="doc-actions no-print">
  <a class="btn secondary" href="/druk/karta">Drukuj kartę (A4)</a>
</div>"""
    return layout("Karta szkoleń", user, body, csrf, flash)


def karta_print(user, rows, csrf="", back_url="/karta"):
    body = f"""<div class="doc">
{_doc_meta('ZDPO/03/04', 'Data wydania 2014-06-30')}
{_doc_header(user['display_name'])}
{_karta_table(rows, False, '', None, show_actions=False)}
</div>
<div class="doc-actions no-print">
  <a class="btn secondary" href="{esc(back_url)}">Wróć</a>
  <button type="button" onclick="window.print()">Drukuj</button>
</div>"""
    return layout("Karta szkoleń — wydruk", user, body, csrf)


# --------------------------------------------------------------------------- #
#  Ocena szkolenia
# --------------------------------------------------------------------------- #
def _ocena_doc(tr, ev, submitted, locked):
    """Zwraca treść dokumentu oceny (bez przycisków)."""
    topic = tr["topic"]
    date = tr["date"]
    podpis = ""
    points = [None, None, None, None]
    if ev is not None:
        topic, date, podpis = ev["topic"], ev["date"], ev["signature"]
        points = [ev["c1"], ev["c2"], ev["c3"], ev["c4"]]
    if submitted:
        topic = submitted.get("temat", topic)
        date = submitted.get("data", date)
        podpis = submitted.get("podpis", podpis)
        for i in range(4):
            v = submitted.get(f"c{i + 1}", "")
            points[i] = int(v) if v.isdigit() else None
    total = sum(p for p in points if p is not None)

    if locked:
        f_temat = f'<span class="fval">{esc(topic)}</span>'
        f_data = f'<span class="fval">{esc(date)}</span>'
        f_podpis = f'<span class="dotted">{esc(podpis) or "&nbsp;"}</span>'
    else:
        f_temat = (f'<input type="text" name="temat" value="{esc(topic)}" '
                   f'placeholder="Temat szkolenia">')
        f_data = (f'<input type="text" name="data" value="{esc(date)}" '
                  f'placeholder="DD.MM.RRRR">')
        f_podpis = (f'<span class="dotted"><input type="text" name="podpis" '
                    f'value="{esc(podpis)}" placeholder="(opcjonalnie)"></span>')

    rows_html = []
    for i, name in enumerate(CRITERIA):
        buttons = []
        for v in range(1, 6):
            sel = " selected" if points[i] == v else ""
            buttons.append(
                f'<button type="button" class="{sel.strip()}" data-v="{v}" '
                f'onclick="wybierz(this)"{" disabled" if locked else ""}>{v}</button>')
        hidden = ("" if locked else
                  f'<input type="hidden" class="pkt" name="c{i + 1}" '
                  f'value="{points[i] if points[i] is not None else ""}">')
        rows_html.append(f"""<tr>
  <td class="center" style="width:14mm">{i + 1}</td>
  <td>{esc(name)}</td>
  <td style="width:70mm"><div class="scale">{''.join(buttons)}</div>{hidden}</td>
</tr>""")
    rows_html.append(f"""<tr>
  <td class="center">5</td>
  <td>Ocena łączna</td>
  <td><div class="total" id="suma">{total}</div></td>
</tr>""")
    rows_html.append(f"""<tr>
  <td class="center">6</td>
  <td>Ocena max</td>
  <td><div class="total">{MAX_SCORE}</div></td>
</tr>""")

    return f"""<h1 class="one-line">KRYTERIA OCENY SKUTECZNOŚCI SZKOLEŃ ZEWNĘTRZNYCH</h1>
<div class="gap-ocena"></div>
<div class="frow"><span class="lbl">Temat szkolenia :</span>{f_temat}</div>
<div class="frow"><span class="lbl">Data szkolenia</span>{f_data}</div>
<div class="gap"></div>
<table class="doc-table">
  <thead>
    <tr>
      <th style="width:14mm">Lp.</th>
      <th>Kryteria Oceny</th>
      <th style="width:70mm">Skala punktacji</th>
    </tr>
  </thead>
  <tbody>
{''.join(rows_html)}
  </tbody>
</table>
<div class="gap"></div>
<div class="note">{esc(NOTE)}</div>
<div class="sig">Data i podpis {f_podpis}</div>"""


_OCENA_JS = """
<script>
function wybierz(btn) {
  var row = btn.closest('tr');
  row.querySelectorAll('.scale button').forEach(function (b) { b.classList.remove('selected'); });
  btn.classList.add('selected');
  row.querySelector('input.pkt').value = btn.dataset.v;
  var suma = 0;
  document.querySelectorAll('input.pkt').forEach(function (i) {
    if (i.value) suma += parseInt(i.value, 10);
  });
  document.getElementById('suma').textContent = suma;
}
</script>"""


def ocena_page(user, tr, ev, csrf, locked, flash=None, submitted=None, back_url="/karta"):
    back_label = ("Wróć do panelu" if urllib.parse.urlsplit(back_url).path == "/admin/szkolenia"
                  else "Wróć do karty")
    powrot = urllib.parse.quote(back_url, safe="")
    print_url = f"/druk/ocena/{tr['id']}?powrot={powrot}"
    if locked:
        body = f"""<div class="doc">{_ocena_doc(tr, ev, None, True)}</div>
<div class="doc-actions no-print">
  <a class="btn secondary" href="{esc(back_url)}">{back_label}</a>
  <a class="btn" href="{print_url}">Drukuj ocenę (A4)</a>
</div>"""
    else:
        info = ""
        if ev is not None:
            info = ('<div class="msg ok">Ocena jest zapisana. Jako administrator możesz ją '
                    'poprawić i zapisać ponownie.</div>')
        body = f"""<form method="post" action="/ocena/{tr['id']}">
  <input type="hidden" name="csrf" value="{esc(csrf)}">
  <input type="hidden" name="powrot" value="{esc(back_url)}">
  <div class="doc">{_ocena_doc(tr, ev, submitted, False)}</div>
  <div class="doc-actions no-print">
    <a class="btn secondary" href="{esc(back_url)}">{back_label}</a>
    {f'<a class="btn secondary" href="{print_url}">Drukuj ocenę (A4)</a>' if ev is not None else ''}
    <button type="submit">Zapisz</button>
  </div>
</form>{_OCENA_JS}"""
    return layout("Ocena szkolenia", user, body, csrf, flash)


def ocena_print(user, tr, ev, csrf="", back_url="/karta"):
    powrot = urllib.parse.quote(back_url, safe="")
    body = f"""<div class="doc">
{_doc_meta('ZDPO/03/09', 'Data wydania: 2022-05-06')}
{_ocena_doc(tr, ev, None, True)}</div>
<div class="doc-actions no-print">
  <a class="btn secondary" href="/ocena/{tr['id']}?powrot={powrot}">Wróć</a>
  <button type="button" onclick="window.print()">Drukuj</button>
</div>"""
    return layout("Ocena szkolenia — wydruk", user, body, csrf)


# --------------------------------------------------------------------------- #
#  Panel administratora — użytkownicy
# --------------------------------------------------------------------------- #
def users_page(user, users, csrf, flash=None):
    rows = []
    for u in users:
        rola = "administrator" if u["role"] == "admin" else "użytkownik"
        status = "aktywne" if u["active"] else "nieaktywne"
        same = u["id"] == user["id"]
        usun = ""
        if not same:
            usun = (f'<form class="inline" method="post" action="/admin/uzytkownicy/{u["id"]}/usun" '
                    f'onsubmit="return confirm(\'Usunąć konto {esc(u["login"])} wraz z jego szkoleniami?\')">'
                    f'<input type="hidden" name="csrf" value="{esc(csrf)}">'
                    f'<button class="btn small danger" type="submit">Usuń</button></form>')
        rows.append(f"""<tr>
  <td>{esc(u['login'])}</td>
  <td>{esc(u['display_name'])}</td>
  <td>{rola}</td>
  <td>{status}</td>
  <td class="center">{u['ile']}</td>
  <td class="actions">
    <a class="btn small secondary" href="/admin/uzytkownicy/{u['id']}/edycja">Edytuj / hasło</a>
    <a class="btn small" href="/admin/szkolenia?dodaj={u['id']}">Dodaj szkolenie</a>
    {usun}
  </td>
</tr>""")
    body = f"""<div class="card">
  <h1>Panel użytkowników</h1>
  <table>
    <thead><tr>
      <th>Login</th><th>Nazwa wyświetlana (imię i nazwisko)</th><th>Rola</th>
      <th>Status</th><th>Szkolenia</th><th>Akcje</th>
    </tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</div>
<div class="card">
  <h2>Utwórz nowe konto</h2>
  <form method="post" action="/admin/uzytkownicy/nowy">
    <input type="hidden" name="csrf" value="{esc(csrf)}">
    <div class="grid2">
      <div class="field">
        <label for="n-login">Login</label>
        <input type="text" id="n-login" name="login" required autocomplete="off">
      </div>
      <div class="field">
        <label for="n-nazwa">Nazwa wyświetlana (imię i nazwisko)</label>
        <input type="text" id="n-nazwa" name="nazwa" required autocomplete="off">
      </div>
      <div class="field">
        <label for="n-haslo">Hasło</label>
        <input type="password" id="n-haslo" name="haslo" required autocomplete="new-password">
      </div>
      <div class="field">
        <label for="n-rola">Rola</label>
        <select id="n-rola" name="rola">
          <option value="user">użytkownik</option>
          <option value="admin">administrator</option>
        </select>
      </div>
    </div>
    <button type="submit">Utwórz konto</button>
  </form>
</div>"""
    return layout("Panel użytkowników", user, body, csrf, flash)


def user_edit_page(user, target, csrf, flash=None):
    rola_user = " selected" if target["role"] == "user" else ""
    rola_admin = " selected" if target["role"] == "admin" else ""
    hide_karta_checked = " checked" if target["hide_karta"] else ""
    body = f"""<div class="card">
  <h1>Edycja konta: {esc(target['login'])}</h1>
  <form method="post" action="/admin/uzytkownicy/{target['id']}/edycja">
    <input type="hidden" name="csrf" value="{esc(csrf)}">
    <div class="grid2">
      <div class="field">
        <label for="e-login">Login</label>
        <input type="text" id="e-login" name="login" value="{esc(target['login'])}" required>
      </div>
      <div class="field">
        <label for="e-nazwa">Nazwa wyświetlana (imię i nazwisko)</label>
        <input type="text" id="e-nazwa" name="nazwa" value="{esc(target['display_name'])}" required>
      </div>
    </div>
    <div class="grid3">
      <div class="field">
        <label for="e-rola">Rola</label>
        <select id="e-rola" name="rola">
          <option value="user"{rola_user}>użytkownik</option>
          <option value="admin"{rola_admin}>administrator</option>
        </select>
      </div>
      <div class="field">
        <label for="e-aktywne">Status</label>
        <select id="e-aktywne" name="aktywne">
          <option value="1"{' selected' if target['active'] else ''}>aktywne</option>
          <option value="0"{' selected' if not target['active'] else ''}>nieaktywne</option>
        </select>
      </div>
      <div class="field">
        <label for="e-hide-karta">Ukrywanie szkoleń</label>
        <label class="checkbox-line" for="e-hide-karta">
          <input type="checkbox" id="e-hide-karta" name="hide_karta" value="1"{hide_karta_checked}>
          <span>Ukryj kartę szkoleń</span>
        </label>
        <div class="hint">Użytkownik nie zobaczy linku „Karta szkoleń” i nie uzyska dostępu do swojego panelu karty.</div>
      </div>
    </div>
    <div class="field">
      <label for="e-haslo">Nowe hasło (zostaw puste, aby nie zmieniać)</label>
      <input type="password" id="e-haslo" name="haslo" autocomplete="new-password">
      <div class="hint">Administrator może ustawić dowolne hasło — użytkownik nie musi znać poprzedniego.</div>
    </div>
    <button type="submit">Zapisz zmiany</button>
    <a class="btn secondary" href="/admin/uzytkownicy">Anuluj</a>
  </form>
</div>"""
    return layout("Edycja konta", user, body, csrf, flash)


# --------------------------------------------------------------------------- #
#  Panel administratora — szkolenia
# --------------------------------------------------------------------------- #
def _user_filter_table(title, table_id, users, selected_ids):
    rows = []
    for u in users:
        checked = u["id"] in selected_ids
        row_class = ' class="selected"' if checked else ""
        checked_attr = " checked" if checked else ""
        checkbox_id = f"filtr-{table_id}-{u['id']}"
        status = "aktywne" if u["active"] else "nieaktywne"
        rows.append(f"""<tr{row_class}>
  <td class="center"><input type="checkbox" id="{checkbox_id}" name="uzytkownicy" value="{u['id']}"{checked_attr}></td>
  <td><label for="{checkbox_id}">{esc(u['display_name'])}</label></td>
  <td>{esc(u['login'])}</td>
  <td>{status}</td>
</tr>""")
    if not rows:
        rows.append('<tr><td colspan="4" class="center">Brak kont w tej grupie.</td></tr>')
    return f"""<div class="user-filter-table">
  <h2>{esc(title)}</h2>
  <table id="{table_id}">
    <thead><tr>
      <th>Wybierz</th><th>Imię i nazwisko</th><th>Login</th><th>Status</th>
    </tr></thead>
    <tbody>{''.join(rows)}</tbody>
  </table>
</div>"""


def trainings_page(user, rows, filters, csrf, flash=None, users=(), preselect=None):
    back_query = {k: v for k, v in filters.items() if v}
    back_url = "/admin/szkolenia"
    if back_query:
        back_url += "?" + urllib.parse.urlencode(back_query, doseq=True)
    powrot = urllib.parse.quote(back_url, safe="")
    selected_users = set(filters.get("uzytkownicy", []))
    admin_users = [u for u in users if u["role"] == "admin"]
    regular_users = [u for u in users if u["role"] == "user"]
    user_filters = (
        _user_filter_table("Administratorzy", "filtry-administratorzy", admin_users, selected_users)
        + _user_filter_table("Użytkownicy", "filtry-uzytkownicy", regular_users, selected_users)
    )
    trs = []
    for r in rows:
        ocena = ("brak" if r["eval_total"] is None
                 else f'{r["eval_total"]}/{MAX_SCORE}')
        trs.append(f"""<tr>
  <td class="center">{r['lp']}</td>
  <td>{esc(r['login'])}</td>
  <td>{esc(r['display_name'])}</td>
  <td class="center">{esc(r['date'])}</td>
  <td>{esc(r['topic'])}</td>
  <td>{esc(r['remarks'])}</td>
  <td class="center">{ocena}</td>
  <td class="actions">
    <a class="btn small" href="/ocena/{r['id']}?powrot={powrot}">OCENA</a>
    <a class="btn small secondary" href="/admin/szkolenia/{r['id']}/edycja?powrot={powrot}">Edytuj</a>
    <a class="btn small secondary" href="/druk/karta?konto={r['user_id']}&amp;powrot={powrot}">Karta</a>
    <form class="inline" method="post" action="/admin/szkolenia/{r['id']}/usun"
          onsubmit="return confirm('Usunąć to szkolenie razem z oceną?')">
      <input type="hidden" name="csrf" value="{esc(csrf)}">
      <button class="btn small danger" type="submit">Usuń</button>
    </form>
  </td>
</tr>""")
    empty = "" if trs else '<tr><td colspan="8" class="center">Brak szkoleń dla podanych filtrów.</td></tr>'
    options = []
    for u in users:
        sel = " selected" if str(u["id"]) == str(preselect) else ""
        nieaktywne = "" if u["active"] else " — konto nieaktywne"
        options.append(f'<option value="{u["id"]}"{sel}>{esc(u["display_name"])} '
                       f'({esc(u["login"])}){nieaktywne}</option>')
    options_html = "".join(options)
    add_card = f"""<div class="card">
  <h2>Dodaj szkolenie dla użytkownika</h2>
  <p class="hint">Rekord trafi do karty wybranego użytkownika — tak, jakby wstawił go on sam.
     Numer Lp. nadaje się automatycznie.</p>
  <form method="post" action="/admin/szkolenia/nowe">
    <input type="hidden" name="csrf" value="{esc(csrf)}">
    <div class="grid2">
      <div class="field">
        <label for="d-user">Użytkownik</label>
        <select id="d-user" name="user_id" required>{options_html}</select>
      </div>
      <div class="field">
        <label for="d-data">Data szkolenia (DD.MM.RRRR)</label>
        <input type="text" id="d-data" name="data" placeholder="DD.MM.RRRR" required
               autocomplete="off">
        <div class="hint" style="margin-top:6px">
          {_calendar_field('d-kalendarz', 'd-data', 'Wybierz z kalendarza')}
        </div>
      </div>
      <div class="field">
        <label for="d-temat">Temat szkolenia</label>
        <input type="text" id="d-temat" name="temat" required>
      </div>
      <div class="field">
        <label for="d-uwagi">Uwagi (szkolenie zewnętrzne/wewnętrzne)</label>
        {_remarks_select('d-uwagi')}
      </div>
    </div>
    <button type="submit">Dodaj szkolenie</button>
  </form>
</div>"""
    body = f"""<div class="card">
  <h1>Szkolenia wszystkich użytkowników</h1>
  <form method="get" action="/admin/szkolenia" style="margin-bottom:14px">
    <p class="hint" style="margin-top:0;margin-bottom:8px">
      Zaznacz jedną lub więcej osób, aby filtrować szkolenia. Brak zaznaczenia oznacza wszystkich użytkowników.
    </p>
    <div class="user-filters">
      {user_filters}
    </div>
    <div class="grid2">
      <div class="field">
        <label for="f-konto">Filtr: konto (login)</label>
        <input type="text" id="f-konto" name="konto" value="{esc(filters['konto'])}"
               placeholder="np. jan.kowalski">
      </div>
      <div class="field">
        <label for="f-nazwa">Filtr: nazwa wyświetlana (nazwisko)</label>
        <input type="text" id="f-nazwa" name="nazwa" value="{esc(filters['nazwa'])}"
               placeholder="np. Kowalski">
      </div>
    </div>
    <button type="submit">Filtruj</button>
    <a class="btn secondary" href="/admin/szkolenia">Wyczyść</a>
  </form>
  <table>
    <thead><tr>
      <th>Lp.</th><th>Konto (login)</th><th>Nazwa wyświetlana</th><th>Data</th>
      <th>Temat szkolenia</th><th>Uwagi</th><th>Ocena</th><th>Akcje</th>
    </tr></thead>
    <tbody>{''.join(trs)}{empty}</tbody>
  </table>
</div>
{add_card}"""
    return layout("Szkolenia", user, body, csrf, flash)


def training_edit_page(user, tr, csrf, flash=None, back_url="/admin/szkolenia"):
    body = f"""<div class="card">
  <h1>Edycja szkolenia</h1>
  <p class="hint">Konto: <b>{esc(tr['login'])}</b> — {esc(tr['display_name'])}, Lp. {tr['lp']}</p>
  <form method="post" action="/admin/szkolenia/{tr['id']}/edycja">
    <input type="hidden" name="csrf" value="{esc(csrf)}">
    <input type="hidden" name="powrot" value="{esc(back_url)}">
    <div class="field">
      <label for="t-data">Data szkolenia (DD.MM.RRRR)</label>
      <input type="text" id="t-data" name="data" value="{esc(tr['date'])}" required>
      <div class="hint" style="margin-top:6px">
        {_calendar_field('t-kalendarz', 't-data', 'Wybierz z kalendarza')}
      </div>
    </div>
    <div class="field">
      <label for="t-temat">Temat szkolenia</label>
      <input type="text" id="t-temat" name="temat" value="{esc(tr['topic'])}" required>
    </div>
    <div class="field">
      <label for="t-uwagi">Uwagi (szkolenie zewnętrzne/wewnętrzne)</label>
      {_remarks_select('t-uwagi', tr['remarks'])}
    </div>
    <button type="submit">Zapisz zmiany</button>
    <a class="btn secondary" href="{esc(back_url)}">Anuluj</a>
  </form>
</div>"""
    return layout("Edycja szkolenia", user, body, csrf, flash)


# --------------------------------------------------------------------------- #
#  Zmiana własnego hasła
# --------------------------------------------------------------------------- #
def password_page(user, csrf, flash=None):
    body = f"""<div class="card" style="max-width:460px">
  <h1>Zmiana hasła</h1>
  <p class="hint">Konto: <b>{esc(user['login'])}</b> — {esc(user['display_name'])}</p>
  <form method="post" action="/haslo">
    <input type="hidden" name="csrf" value="{esc(csrf)}">
    <div class="field">
      <label for="h-stare">Obecne hasło</label>
      <input type="password" id="h-stare" name="stare" required autocomplete="current-password">
    </div>
    <div class="field">
      <label for="h-nowe">Nowe hasło (min. 6 znaków)</label>
      <input type="password" id="h-nowe" name="nowe" required autocomplete="new-password">
    </div>
    <div class="field">
      <label for="h-powtorz">Powtórz nowe hasło</label>
      <input type="password" id="h-powtorz" name="powtorz" required autocomplete="new-password">
    </div>
    <button type="submit">Zmień hasło</button>
  </form>
</div>"""
    return layout("Zmiana hasła", user, body, csrf, flash)
