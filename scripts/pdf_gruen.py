"""Grün in den Karten-PDFs auf das Grün vom „Advent Pop-up“ umstellen (Martin, 01.12.2026:
„Pop-up-Grün überall verwenden, es ersetzt das dunkle Grün“).

Ersetzt in allen Inhaltsströmen (Seiten und verschachtelte Formulare) die Füll- und Strichfarbe
#214b37 (Erics Kartengrün: Balken, Titel, Linien, Rahmen) durch #245c43. Text in #19392b und die
übrigen Farben bleiben. Das Rasterbild mit den drei Austerngrößen (417 × 243, grüne Linien auf Creme)
wird auf dasselbe Grün umgefärbt.

Aufruf: python3 scripts/pdf_gruen.py EIN.pdf AUS.pdf
"""
import sys
import zlib

import numpy as np
import pikepdf
from PIL import Image

ALT = (0x21, 0x4B, 0x37)
NEU = (0x24, 0x5C, 0x43)
CREME = (0xF8, 0xF3, 0xE8)


def gleich(werte, ziel, tol=0.006):
    return len(werte) == 3 and all(abs(float(w) - z / 255) <= tol for w, z in zip(werte, ziel))


def main(ein, aus):
    pdf = pikepdf.open(ein)
    gesehen = set()
    n_ops = n_bilder = 0

    def bild_umfaerben(xo):
        nonlocal n_bilder
        if xo.get("/Width") != 417 or xo.get("/Height") != 243:
            return
        pim = pikepdf.PdfImage(xo)
        a = np.array(pim.as_pil_image().convert("RGB")).astype(float)
        creme = np.array(CREME, float)
        alt = np.array(ALT, float)
        neu = np.array(NEU, float)
        # Anteil „Linie“ je Pixel aus dem Abstand zur Creme (Luminanz), dann neu mischen
        lum = a.mean(2)
        t = np.clip((creme.mean() - lum) / (creme.mean() - alt.mean()), 0, 1)[..., None]
        b = np.clip(creme + (neu - creme) * t, 0, 255).astype(np.uint8)
        roh = Image.fromarray(b, "RGB").tobytes()
        xo.write(zlib.compress(roh, 9), filter=pikepdf.Name.FlateDecode)
        for k in ("/DecodeParms",):
            if k in xo:
                del xo[k]
        xo.ColorSpace = pikepdf.Name.DeviceRGB
        xo.BitsPerComponent = 8
        n_bilder += 1

    def strom(obj, res):
        nonlocal n_ops
        ops = []
        geaendert = False
        for op in pikepdf.parse_content_stream(obj):
            name = str(op.operator)
            if name in ("rg", "RG") and gleich(op.operands, ALT):
                ops.append(pikepdf.ContentStreamInstruction([round(c / 255, 6) for c in NEU], op.operator))
                geaendert = True
                n_ops += 1
            else:
                ops.append(op)
        if geaendert:
            obj.write(pikepdf.unparse_content_stream(ops))
        if res is not None and "/XObject" in res:
            for _, xo in res.XObject.items():
                if xo.objgen in gesehen:
                    continue
                gesehen.add(xo.objgen)
                if xo.get("/Subtype") == "/Form":
                    strom(xo, xo.get("/Resources"))
                elif xo.get("/Subtype") == "/Image":
                    bild_umfaerben(xo)

    for seite in pdf.pages:
        inhalt = seite.obj.Contents
        if isinstance(inhalt, pikepdf.Array):
            seite.contents_coalesce()
        strom(seite.obj.Contents, seite.Resources)
    pdf.save(aus, compress_streams=True, object_stream_mode=pikepdf.ObjectStreamMode.generate)
    print(f"{n_ops} Farbbefehle und {n_bilder} Bild(er) umgefärbt -> {aus}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
