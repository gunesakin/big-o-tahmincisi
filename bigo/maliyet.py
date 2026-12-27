"""Karmaşıklık sınıfları: (n!)^f · c^n · n^a · log^b n biçiminde bir büyüklük."""
import math
from dataclasses import dataclass

_USLER = str.maketrans("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹")


@dataclass(frozen=True, order=True)
class Maliyet:
    # Alanların sırası büyüme hızının sırasıdır, bu yüzden max() doğru çalışır.
    fakt: int = 0
    taban: float = 1.0
    us: float = 0.0
    log: float = 0.0

    def __mul__(self, o):
        return Maliyet(self.fakt + o.fakt, self.taban * o.taban, self.us + o.us, self.log + o.log)

    def kuvvet(self, k):
        return Maliyet(round(self.fakt * k), self.taban ** k, self.us * k, self.log * k)

    def yerine(self, boyut):
        """n yerine başka bir büyüklük koyar: O(n²) ve boyut=√n ise O(n)."""
        if boyut == SABIT:
            return SABIT
        if self.fakt or self.taban > 1:
            return self
        sonuc = boyut.kuvvet(self.us)
        if self.log and (boyut.us or boyut.taban > 1 or boyut.fakt):
            sonuc = sonuc * Maliyet(log=self.log)
        return sonuc

    def deger(self, n):
        return (math.factorial(n) ** self.fakt * self.taban ** n * n ** self.us
                * math.log2(max(n, 2)) ** self.log)

    @property
    def ustel_mi(self):
        return self.fakt > 0 or self.taban > 1

    def __str__(self):
        p = []
        if self.us:
            if self.us == 0.5:
                p.append("√n")
            elif self.us == int(self.us):
                p.append("n" + ("" if self.us == 1 else str(int(self.us)).translate(_USLER)))
            else:
                p.append(f"n^{self.us:.2f}")
        if self.log:
            p.append("log" + ("" if self.log == 1 else f"{self.log:g}".translate(_USLER)) + " n")
        metin = " ".join(p)
        buyuk = []
        if self.taban > 1:
            buyuk.append(f"{self.taban:.3g}^n")
        if self.fakt:
            buyuk.append("n!" if self.fakt == 1 else f"(n!)^{self.fakt}")
        return "O(" + (" · ".join(([metin] if metin else []) + buyuk) or "1") + ")"


SABIT = Maliyet()
LOG = Maliyet(log=1)
N = Maliyet(us=1)
KOK = Maliyet(us=.5)
NLOGN = Maliyet(us=1, log=1)
FAKT = Maliyet(fakt=1)


def ustel(c):
    return Maliyet(taban=float(c))
