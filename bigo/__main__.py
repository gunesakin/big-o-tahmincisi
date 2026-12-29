"""Komut satırı:  python -m bigo dosya.py [fonksiyon] [--olc]"""
import sys

from .olcum import karsilastir, olc
from .statik import analiz_et


def ana():
    args = [a for a in sys.argv[1:] if a != "--olc"]
    if not args:
        raise SystemExit(__doc__)
    with open(args[0], encoding="utf-8") as f:
        kod = f.read()
    raporlar = analiz_et(kod)
    if len(args) > 1 and args[1] not in raporlar:
        raise SystemExit(f"'{args[1]}' bulunamadı. Fonksiyonlar: {', '.join(raporlar)}")
    for ad in args[1:2] or raporlar:
        r = raporlar[ad]
        print(f"\n{ad}: {r.maliyet}" + ("  (güven düşük)" if r.guven == "düşük" else ""))
        for satir, metin in r.notlar:
            print(f"  satır {satir}: {metin}")
        for u in r.uyarilar:
            print(f"  ! {u}")
        if "--olc" in sys.argv:
            o = olc(kod, ad, r.girdi, r.maliyet)
            print(f"  ölçüm {r.girdi}: {o.secilen or '-'}  {karsilastir(r.maliyet, o)[1]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")   # √, ² ve ✓ her dildeki Windows'ta yazılabilsin
    ana()
