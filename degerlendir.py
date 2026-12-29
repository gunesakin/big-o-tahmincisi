"""Aracı, cevabı bilinen örneklerle sınar.

python degerlendir.py         yalnızca statik tahmin (anında)
python degerlendir.py --olc   ölçümle birlikte (yaklaşık yarım dakika)
"""
import sys
from concurrent.futures import ThreadPoolExecutor

from bigo.olcum import karsilastir, olc
from bigo.ornekler import GIRDILER, ORNEKLER
from bigo.statik import analiz_et


def sonuclar(ornekler=ORNEKLER):
    for ad, beklenen, kod in ornekler:
        rapor = list(analiz_et(kod).values())[-1]
        yield ad, beklenen, kod, rapor, str(beklenen) == str(rapor.maliyet)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")   # √, ² ve ✓ her dildeki Windows'ta yazılabilsin
    liste = list(sonuclar())
    olcumler = [None] * len(liste)
    if "--olc" in sys.argv:
        with ThreadPoolExecutor(3) as havuz:   # çekirdekleri doldurmadan, ölçümler birbirini etkilemesin
            olcumler = list(havuz.map(
                lambda x: olc(x[2], x[3].ad, GIRDILER.get(x[0], x[3].girdi), x[3].maliyet, 1.5), liste))
    for (ad, beklenen, _, r, dogru), o in zip(liste, olcumler):
        ek = f"ölçüm {str(o.secilen):12} {karsilastir(r.maliyet, o)[0]:9} {o.hata}" if o else ""
        print(f"{'✓' if dogru else '✗'} {ad:33} beklenen {str(beklenen):11} tahmin {str(r.maliyet):13} {ek}".rstrip())
    print(f"\nDoğru tahmin: {sum(x[4] for x in liste)}/{len(liste)}")
