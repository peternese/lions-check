#!/usr/bin/env python3
"""Prueft den Lions-Adventskalender Langenfeld auf eigene Losnummern
und erzeugt daraus eine statische index.html (fuer GitHub Pages)."""

import html
import re
import sys
import urllib.request
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from zoneinfo import ZoneInfo

URL = "https://langenfeld.lions.de/adventskalender-2026"
MY_NUMBERS = ["5842", "1585", "1179", "5602"]
OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "public") / "index.html"


class TableParser(HTMLParser):
    """Sammelt alle Tabellenzeilen als Listen von Zelltexten."""

    def __init__(self):
        super().__init__()
        self.rows, self._row, self._cell = [], None, None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Losnummern-Check)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode(r.headers.get_content_charset() or "utf-8", "replace")


def find_hits(rows):
    """Exakter Treffer: eine Zelle besteht genau aus der Losnummer."""
    header = next((r for r in rows if any("Gewinnnummer" in c for c in r)), None)
    hits = []
    for row in rows:
        if row is header:
            continue
        for cell in row:
            if cell.strip() in MY_NUMBERS:
                info = dict(zip(header, row)) if header and len(header) == len(row) else {}
                hits.append((cell.strip(), row, info))
    return hits


def render(hits, error, n_rows, checked_at):
    chips = "".join(
        f'<span class="chip{" win" if any(h[0] == n for h in hits) else ""}">{n}</span>'
        for n in MY_NUMBERS
    )
    if error:
        status = f'<div class="box err">⚠️ Seite konnte nicht geprüft werden<br><small>{html.escape(error)}</small></div>'
    elif hits:
        items = ""
        for num, row, info in hits:
            detail = " · ".join(f"{html.escape(k)}: {html.escape(v)}" for k, v in info.items()) \
                or html.escape(" · ".join(row))
            items += f"<li><b>{num}</b><br><small>{detail}</small></li>"
        nums = ", ".join(sorted({h[0] for h in hits}))
        status = f'<div class="box win">🎉 Gewinn gefunden für {nums}!<ul>{items}</ul></div>'
    else:
        status = '<div class="box none">Leider kein Gewinn gefunden</div>'

    return f"""<!DOCTYPE html>
<html lang="de"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Lions Adventskalender – Meine Lose</title>
<style>
 body{{font-family:system-ui,sans-serif;max-width:560px;margin:0 auto;padding:24px 16px;background:#f6f3ee;color:#222}}
 h1{{font-size:1.3rem;margin:0 0 4px}} .sub{{color:#666;font-size:.9rem;margin-bottom:20px}}
 .chips{{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:24px}}
 .chip{{background:#fff;border:1px solid #ccc;border-radius:999px;padding:6px 14px;font-weight:600;font-variant-numeric:tabular-nums}}
 .chip.win{{background:#1f7a3a;color:#fff;border-color:#1f7a3a}}
 .box{{border-radius:12px;padding:24px;font-size:1.25rem;font-weight:600;text-align:center}}
 .box ul{{text-align:left;font-size:1rem;font-weight:400}} .box li{{margin:8px 0}}
 .none{{background:#fff;border:1px solid #ddd}} .win{{background:#e3f4e8;border:2px solid #1f7a3a}}
 .err{{background:#fdecea;border:1px solid #d33}}
 footer{{margin-top:24px;font-size:.85rem;color:#666}} a{{color:#0b5cad}}
</style></head><body>
<h1>Lions Adventskalender Langenfeld 2026</h1>
<div class="sub">Meine Losnummern</div>
<div class="chips">{chips}</div>
{status}
<footer>Zuletzt geprüft: {checked_at} · {n_rows} Gewinnnummern auf der Seite<br>
Quelle: <a href="{URL}">{URL}</a></footer>
</body></html>"""


def main():
    checked_at = datetime.now(ZoneInfo("Europe/Berlin")).strftime("%d.%m.%Y, %H:%M Uhr")
    hits, error, n_rows = [], None, 0
    try:
        p = TableParser()
        p.feed(fetch(URL))
        data_rows = [r for r in p.rows if not any("Gewinnnummer" in c for c in r)]
        n_rows = len(data_rows)
        hits = find_hits(p.rows)
        if n_rows == 0:
            error = "Keine Tabelle gefunden – evtl. hat sich die Seite geändert."
    except Exception as e:  # noqa: BLE001
        error = str(e)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(render(hits, error, n_rows, checked_at), encoding="utf-8")
    print(f"{n_rows} Zeilen, Treffer: {[h[0] for h in hits]}, Fehler: {error}")


if __name__ == "__main__":
    main()
