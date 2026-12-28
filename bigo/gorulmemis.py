"""Araç yazılırken bakılmayan sınama örnekleri. Beklenen değer en kötü durumdur."""
from .maliyet import FAKT, LOG, N, NLOGN, SABIT, Maliyet, ustel

N2 = N.kuvvet(2)

GORULMEMIS = [
("Seçmeli sıralama", N2, """
def secmeli(dizi):
    for i in range(len(dizi)):
        en_kucuk = i
        for j in range(i + 1, len(dizi)):
            if dizi[j] < dizi[en_kucuk]:
                en_kucuk = j
        dizi[i], dizi[en_kucuk] = dizi[en_kucuk], dizi[i]
    return dizi
"""),
("Palindrom", N, """
def palindrom(s):
    return s == s[::-1]
"""),
("Anagram", NLOGN, """
def anagram(s, t):
    return sorted(s) == sorted(t)
"""),
("İki toplam (sözlük)", N, """
def iki_toplam(sayilar, hedef):
    yer = {}
    for i, x in enumerate(sayilar):
        if hedef - x in yer:
            return [yer[hedef - x], i]
        yer[x] = i
    return []
"""),
("Kadane", N, """
def en_buyuk_alt_dizi(a):
    en_iyi = simdiki = a[0]
    for x in a[1:]:
        simdiki = max(x, simdiki + x)
        en_iyi = max(en_iyi, simdiki)
    return en_iyi
"""),
("Alt kümeler (geri izleme)", Maliyet(taban=2.0, us=1), """
def alt_kumeler(a):
    sonuc = []
    def gez(i, secilen):
        if i == len(a):
            sonuc.append(secilen)
            return
        gez(i + 1, secilen)
        gez(i + 1, secilen + [a[i]])
    gez(0, [])
    return sonuc
"""),
("Ağaç yüksekliği", N, """
def yukseklik(dugum):
    if dugum is None:
        return 0
    return 1 + max(yukseklik(dugum.sol), yukseklik(dugum.sag))
"""),
("Bağlı liste çevirme", N, """
def cevir(bas):
    onceki = None
    while bas:
        bas.sonraki, onceki, bas = onceki, bas, bas.sonraki
    return onceki
"""),
("Merdiven (tablo)", N, """
def merdiven(n):
    yol = [1, 1]
    for i in range(2, n + 1):
        yol.append(yol[i - 1] + yol[i - 2])
    return yol[n]
"""),
("Asal eleği", Maliyet(us=1, log=1), """
def elek(n):
    asal = [True] * (n + 1)
    for i in range(2, n + 1):
        if asal[i]:
            for j in range(2 * i, n + 1, i):
                asal[j] = False
    return asal
"""),
("Matris devriği", N2, """
def devrik(m):
    return [[satir[i] for satir in m] for i in range(len(m[0]))]
"""),
("Heap sıralama", NLOGN, """
import heapq
def heap_sirala(a):
    heapq.heapify(a)
    return [heapq.heappop(a) for _ in range(len(a))]
"""),
("Kelime sayımı", N, """
def say(metin):
    sayac = {}
    for k in metin.split():
        sayac[k] = sayac.get(k, 0) + 1
    return sayac
"""),
("Ortadan tahmin (tamsayı karekök)", LOG, """
def karekok(n):
    lo, hi = 0, n
    while lo < hi:
        mid = lo + (hi - lo + 1) // 2
        if mid * mid <= n:
            lo = mid
        else:
            hi = mid - 1
    return lo
"""),
("N vezir", FAKT, """
def vezir(n, satir=0, sutunlar=()):
    if satir == n:
        return 1
    adet = 0
    for s in range(n):
        if all(s != c and abs(s - c) != satir - r for r, c in enumerate(sutunlar)):
            adet += vezir(n, satir + 1, sutunlar + (s,))
    return adet
"""),
("Pascal üçgeni", N2, """
def pascal(n):
    ucgen = [[1]]
    for _ in range(n - 1):
        son = ucgen[-1]
        ucgen.append([1] + [son[i] + son[i + 1] for i in range(len(son) - 1)] + [1])
    return ucgen
"""),
]
