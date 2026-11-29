#!/usr/bin/env python3
"""Bildstil „Frisch & Farbig“ für L'ANNÉE.
Aufruf: bildstil_frisch.py EINGABE AUSGABE [--breite 1000] [--hoehe 1333] [--waerme 0]
Schritte: leichter Weißabgleich, Tonwerte spreizen, sanfte S-Kurve mit
angehobenen Tiefen, Dynamik (wenig gesättigte Farben stärker), Klarheit, Schärfe.
"""
import sys, argparse
import numpy as np
from PIL import Image, ImageFilter, ImageOps

def srgb_to_lin(c): return np.where(c <= 0.04045, c/12.92, ((c+0.055)/1.055)**2.4)
def lin_to_srgb(c): return np.where(c <= 0.0031308, c*12.92, 1.055*np.power(np.clip(c,0,None),1/2.4)-0.055)

def rgb_to_hsv(a):
    r,g,b = a[...,0],a[...,1],a[...,2]
    mx = a.max(-1); mn = a.min(-1); d = mx-mn
    h = np.zeros_like(mx)
    m = d > 1e-6
    rc = np.where(m,(mx-r)/np.where(m,d,1),0); gc = np.where(m,(mx-g)/np.where(m,d,1),0); bc = np.where(m,(mx-b)/np.where(m,d,1),0)
    h = np.where(r==mx, bc-gc, np.where(g==mx, 2+rc-bc, 4+gc-rc))
    h = (h/6.0) % 1.0
    s = np.where(mx>1e-6, d/np.where(mx>1e-6,mx,1), 0)
    return h, s, mx

def hsv_to_rgb(h,s,v):
    i = np.floor(h*6).astype(int) % 6
    f = h*6 - np.floor(h*6)
    p = v*(1-s); q = v*(1-s*f); t = v*(1-s*(1-f))
    out = np.zeros(h.shape+(3,))
    for k,(R,G,B) in enumerate([(v,t,p),(q,v,p),(p,v,t),(p,q,v),(t,p,v),(v,p,q)]):
        m = i==k
        out[...,0][m]=R[m]; out[...,1][m]=G[m]; out[...,2][m]=B[m]
    return out

def frisch(img, waerme=0.0, dynamik=0.55, wb=0.4):
    a = np.asarray(img.convert('RGB')).astype(np.float64)/255.0
    lin = srgb_to_lin(a)
    # 1) Weißabgleich (teilweise, Grauwelt auf mittleren Tönen) – entfernt Farbstich, lässt Stimmung
    lum = 0.2126*lin[...,0]+0.7152*lin[...,1]+0.0722*lin[...,2]
    mid = (lum > np.percentile(lum,20)) & (lum < np.percentile(lum,95))
    means = lin[mid].mean(0)
    gain = (means.mean()/means)**wb
    gain = gain/ (gain @ np.array([0.2126,0.7152,0.0722]))
    lin = lin*gain
    # Wärme (positiv = wärmer)
    lin = lin*np.array([1+0.04*waerme, 1.0, 1-0.05*waerme])
    a = np.clip(lin_to_srgb(np.clip(lin,0,1)),0,1)
    # 2) Tonwerte spreizen (Luminanz, 0,4 % / 99,6 %)
    L = 0.2126*a[...,0]+0.7152*a[...,1]+0.0722*a[...,2]
    lo, hi = np.percentile(L,0.4), np.percentile(L,99.6)
    hi = max(hi, lo+0.2)
    a = np.clip((a-lo)/(hi-lo),0,1)
    # 3) Kurve: Tiefen leicht angehoben, Mitten offen, sanftes S, Lichter geschützt
    x = a
    lift = 0.035
    x = lift + (1-lift)*x
    gamma = 0.92
    x = x**gamma
    s_amt = 0.22
    x = x + s_amt*(x - x**2)*(2*x-1)  # sanftes S
    x = np.clip(x,0,1)
    # Lichter weich abrollen
    k = 0.92
    x = np.where(x>k, k + (1-k)*np.tanh((x-k)/(1-k)), x)
    a = np.clip(x,0,1)
    # 4) Dynamik: wenig gesättigte Farben stärker, kräftige kaum
    h,s,v = rgb_to_hsv(a)
    s2 = s*(1 + dynamik*(1-s)**1.6) + 0.04*s
    # Grüntöne einen Hauch Richtung Smaragd, Gelb-Orange leuchtender
    hue_deg = h*360
    green = np.exp(-((hue_deg-100)/35)**2)
    h = (h + (green*8/360)) % 1.0
    warm = np.exp(-((hue_deg-35)/25)**2)
    s2 = s2*(1+0.10*warm)
    s2 = np.clip(s2,0,0.97)
    a = hsv_to_rgb(h,s2,v)
    out = Image.fromarray((np.clip(a,0,1)*255+0.5).astype(np.uint8))
    # 5) Klarheit (großer Radius, wenig) und feine Schärfe
    out = out.filter(ImageFilter.UnsharpMask(radius=24, percent=28, threshold=2))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('ein'); ap.add_argument('aus')
    ap.add_argument('--breite', type=int, default=1000)
    ap.add_argument('--hoehe', type=int, default=1333)
    ap.add_argument('--waerme', type=float, default=0.0)
    ap.add_argument('--dynamik', type=float, default=0.55)
    ap.add_argument('--fokus', default='0.5,0.5', help='Bildausschnitt x,y (0–1)')
    ap.add_argument('--qualitaet', type=int, default=82)
    o = ap.parse_args()
    im = ImageOps.exif_transpose(Image.open(o.ein)).convert('RGB')
    fx, fy = map(float, o.fokus.split(','))
    im = ImageOps.fit(im, (o.breite, o.hoehe), Image.LANCZOS, centering=(fx, fy))
    out = frisch(im, waerme=o.waerme, dynamik=o.dynamik)
    out = out.filter(ImageFilter.UnsharpMask(radius=0.8, percent=40, threshold=1))
    out.save(o.aus, 'WEBP', quality=o.qualitaet, method=6)

if __name__ == '__main__':
    main()
