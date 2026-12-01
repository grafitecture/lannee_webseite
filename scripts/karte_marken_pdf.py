"""Dritte PDF-Seite „Unsere Marken“ für die Pop-up-Karte (Martin, 01.12.2026).

Nimmt die Logos aus dist/popup/karte/index.html (Abschnitt #marken), setzt sie mit Chrome auf eine
Seite im Format der Karten-PDF (420,945 × 493,276 pt) und hängt sie als Seite 3 an das PDF an.
Rahmen (Wellenlinie links/rechts/unten, Muscheln in den Ecken) und Creme-Grund kommen als Vektor
aus Seite 1 (alles außer dem Rahmen weggeschnitten). Logos und Titel im Grün vom „Advent Pop-up“ (#245c43),
Titel in Liberation Serif Italic 24,5 pt wie „Speisen“/„Getränke“.

Aufruf (Vorschau-Server muss laufen: npm run dev):
  python3 scripts/karte_marken_pdf.py EINGANG.pdf AUSGANG.pdf
EINGANG = PDF mit den zwei Seiten Speisen/Getränke (aus dem Git-Verlauf, vorher mit pdf_gruen.py umgefärbt), AUSGANG = neues PDF mit 3 Seiten.
"""
import asyncio
import base64
import re
import sys
import tempfile
from pathlib import Path

import pikepdf
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parent.parent
KARTE = ROOT / "dist/popup/karte/index.html"
SERVER = "http://localhost:4321"
PDF_GRUEN = (0x24, 0x5C, 0x43)  # Grün vom „Advent Pop-up“ (seit 01.12.2026 auch im PDF, siehe pdf_gruen.py)
WEB_GRUEN = "#245c43"  # Grün vom „Advent Pop-up“ (Web)
W_PT, H_PT = 420.945, 493.276


def logos_html():
    s = KARTE.read_text(encoding="utf-8")
    ul = re.search(r'<ul class="marken">(.*?)</ul>', s, re.S).group(1)
    defs = re.search(r'<svg class="sr-only".*?</defs></svg>', s, re.S).group(0)
    r, g, b = (c / 255 for c in PDF_GRUEN)
    # Filter: Web-Grün -> PDF-Grün
    defs = re.sub(r'0 0 0 0 [0-9.]+  0 0 0 0 [0-9.]+  0 0 0 0 [0-9.]+',
                  f'0 0 0 0 {r:.4f}  0 0 0 0 {g:.4f}  0 0 0 0 {b:.4f}', defs)
    ul = ul.replace(WEB_GRUEN, "#%02x%02x%02x" % PDF_GRUEN)
    return ul, defs


SEITE = """<!doctype html><html lang="de"><head><meta charset="utf-8"><style>
@page{{size:{w}pt {h}pt;margin:0}}
html,body{{margin:0;background:transparent}}
body{{width:{w}pt;height:{h}pt;position:relative;font-family:"Liberation Serif",serif;color:#245c43}}
.titel{{position:absolute;left:31pt;right:31pt;top:15.2pt;margin:0;display:flex;align-items:center;gap:8pt;
  font-style:italic;font-weight:400;font-size:24.5pt;line-height:1.1}}
.linie{{flex:1;position:relative;height:0;border-top:.75pt solid #245c43}}
.linie::after{{content:"";position:absolute;top:-1.95pt;width:0;height:0;border:1.6pt solid #245c43;border-radius:50%}}
.linie-l::after{{right:-1.6pt}}
.linie-r::after{{left:-1.6pt}}
ul{{position:absolute;left:31pt;right:31pt;top:58pt;bottom:36pt;margin:0;padding:0;list-style:none;
  display:flex;flex-wrap:wrap;justify-content:center;align-content:space-evenly}}
li{{flex:0 0 33.333%;height:62pt;display:flex;justify-content:center;align-items:center}}
.marke{{--h:30pt;display:block;width:min(96pt, calc(var(--h) * var(--ratio, 3)));height:auto;aspect-ratio:var(--ratio, 3);overflow:hidden}}
.bruch-mark{{--ratio:2.566}} .jacquesson-mark{{--ratio:2.75}} .kys-marine-mark{{--ratio:3.284}}
.orangina-mark{{--ratio:3.8776}} .coca-cola-mark{{--ratio:3.1801}} .schweppes-wordmark-mark{{--ratio:3.4483}}
.pelforth-mark{{--ratio:4.325}} .weinrefugium-mark{{--ratio:1.2842}} .der-franzos-mark{{--ratio:0.914}}
.perrier-mark{{--ratio:1.4516}} .lillet-mark{{--ratio:4.8}} .oyster-gin-mark{{--ratio:1.68}} .citadelle-mark{{--ratio:2.3798}}
.der-franzos-mark,.weinrefugium-mark,.perrier-mark,.oyster-gin-mark{{--h:39pt}}
.der-franzos-mark{{--h:50pt}}
.sr-only{{position:absolute;width:0;height:0;overflow:hidden}}
</style></head><body>
<h1 class="titel"><span class="linie linie-l"></span>Unsere Marken<span class="linie linie-r"></span></h1>
<ul>{ul}</ul>
{defs}
</body></html>"""


async def logos_pdf(ziel):
    """Logos werden vorher als PNG mit Transparenz (3-fach, rund 290 dpi) aufgenommen und als Bilder gesetzt –
    die SVG-Filter würden im PDF sonst mit hellen Kanten um die Bildflächen gerastert."""
    ul, defs = logos_html()
    html = SEITE.format(w=W_PT, h=H_PT, ul=ul, defs=defs)
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path="/usr/bin/google-chrome")
        # Der Vorschau-Server liefert die CSP der Website (kein Inline-Style) – fürs Drucken umgehen
        pg = await b.new_page(bypass_csp=True, device_scale_factor=3,
                              viewport={"width": round(W_PT * 4 / 3), "height": round(H_PT * 4 / 3)})
        await pg.goto(SERVER + "/popup/karte/", wait_until="networkidle")
        await pg.set_content(html, wait_until="networkidle")
        await pg.wait_for_timeout(500)
        marken = await pg.query_selector_all(".marke")
        bilder = []
        for m in marken:
            png = await m.screenshot(omit_background=True)
            bilder.append(base64.b64encode(png).decode())
        await pg.evaluate("""(bilder) => {
            document.querySelectorAll('.marke').forEach((m, i) => {
              const r = m.getBoundingClientRect();
              const img = document.createElement('img');
              img.src = 'data:image/png;base64,' + bilder[i];
              img.alt = m.getAttribute('aria-label') || '';
              img.style.width = r.width + 'px'; img.style.height = r.height + 'px'; img.style.display = 'block';
              m.replaceWith(img);
            });
        }""", bilder)
        await pg.wait_for_timeout(300)
        await pg.pdf(path=ziel, width=f"{W_PT / 72:.6f}in", height=f"{H_PT / 72:.6f}in", print_background=False,
                     margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        await b.close()


def main(ein, aus):
    tmp = Path(tempfile.mkdtemp()) / "logos.pdf"
    asyncio.run(logos_pdf(tmp))
    pdf = pikepdf.open(ein)
    assert len(pdf.pages) == 2, "Eingang muss die zwei Seiten Speisen/Getränke haben"
    pdf.pages.append(pdf.pages[0])
    neu = pdf.pages[2]
    alt = pikepdf.unparse_content_stream(pikepdf.parse_content_stream(pdf.pages[0]))

    # Die Formulare von Seite 1 enthalten auch den Text der Speisen – für Seite 3 Kopien ohne Text (BT…ET)
    # und ohne Bilder anlegen, sonst stünde „Speisen …“ unsichtbar, aber auslesbar auf Seite 3.
    def ohne_text(res):
        neu_res = pikepdf.Dictionary({k: v for k, v in res.items() if k != "/XObject"})
        if "/XObject" in res:
            xo = pikepdf.Dictionary()
            for k, v in res.XObject.items():
                if v.get("/Subtype") == "/Form":
                    xo[k] = form_ohne_text(v)
            neu_res.XObject = xo
        return neu_res

    def form_ohne_text(form):
        res = form.get("/Resources", pikepdf.Dictionary())
        formulare = {str(k) for k, v in res.get("/XObject", {}).items() if v.get("/Subtype") == "/Form"}
        ops, im_text = [], False
        for op in pikepdf.parse_content_stream(form):
            name = str(op.operator)
            if name == "BT":
                im_text = True
            elif name == "ET":
                im_text = False
                continue
            if im_text or name in ("BI", "ID", "EI"):
                continue
            if name == "Do" and str(op.operands[0]) not in formulare:
                continue  # Bilder weglassen
            ops.append(op)
        kopie = pdf.make_stream(pikepdf.unparse_content_stream(ops))
        for k, v in form.items():
            if k not in ("/Length", "/Filter", "/DecodeParms", "/Resources"):
                kopie[k] = v
        if "/Resources" in form:
            kopie.Resources = ohne_text(form.Resources)
        return kopie

    neu.obj.Resources = ohne_text(pdf.pages[0].Resources)
    # Rahmen von Seite 1: links/rechts je 25 pt, unten 20 pt, Muscheln in den unteren Ecken 38,5 × 42 pt
    clip = (f"0 0 25 {H_PT} re {W_PT - 25:.3f} 0 25 {H_PT} re 0 0 {W_PT} 20 re "
            f"0 0 38.5 42 re {W_PT - 38.5:.3f} 0 38.5 42 re W n\n").encode()
    grund = b"q .972549 .952941 .909804 rg 11 11 398.9449 573.2756 re f Q\n"
    neu.obj.Contents = pdf.make_stream(grund + b"q\n" + clip + alt + b"\nQ\n")
    logos = pikepdf.open(tmp)
    neu.add_overlay(logos.pages[0])
    pdf.save(aus, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
