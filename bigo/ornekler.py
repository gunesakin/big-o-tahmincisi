"""Cevabı bilinen örnekler: (ad, beklenen, kod). Beklenen değer EN KÖTÜ durumdur.

Aracın yanıldığı örnekler de bilerek burada; doğruluk oranı bunlarla birlikte hesaplanır.
"""
from .maliyet import FAKT, KOK, LOG, N, NLOGN, SABIT, Maliyet, ustel

N2, N3 = N.kuvvet(2), N.kuvvet(3)

# Önerilen girdi en kötü durumu tetiklemiyorsa ölçümde bunlar kullanılır.
GIRDILER = {
    "Asal kontrolü": "(asal(n),)",
    "Öklid (EBOB)": "fibonacci(n)",
    "Hızlı üs alma": "(1, n)",
}

ORNEKLER = [
("İlk eleman", SABIT, """
def ilk(a):
    return a[0]
"""),
("Doğrusal arama", N, """
def ara(a, hedef):
    for i in range(len(a)):
        if a[i] == hedef:
            return i
    return -1
"""),
("İkili arama", LOG, """
def ikili_ara(a, hedef):
    sol, sag = 0, len(a) - 1
    while sol <= sag:
        orta = (sol + sag) // 2
        if a[orta] == hedef:
            return orta
        if a[orta] < hedef:
            sol = orta + 1
        else:
            sag = orta - 1
    return -1
"""),
("İkili arama (özyinelemeli)", LOG, """
def ara(a, hedef, sol, sag):
    if sol > sag:
        return -1
    orta = (sol + sag) // 2
    if a[orta] == hedef:
        return orta
    if a[orta] < hedef:
        return ara(a, hedef, orta + 1, sag)
    return ara(a, hedef, sol, orta - 1)
"""),
("Kabarcık sıralama", N2, """
def kabarcik(a):
    n = len(a)
    for i in range(n):
        for j in range(n - i - 1):
            if a[j] > a[j + 1]:
                a[j], a[j + 1] = a[j + 1], a[j]
    return a
"""),
("Eklemeli sıralama", N2, """
def eklemeli(a):
    for i in range(1, len(a)):
        x = a[i]
        j = i - 1
        while j >= 0 and a[j] > x:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = x
    return a
"""),
("Birleştirmeli sıralama", NLOGN, """
def birlestir(x, y):
    sonuc, i, j = [], 0, 0
    while i < len(x) and j < len(y):
        if x[i] <= y[j]:
            sonuc.append(x[i])
            i += 1
        else:
            sonuc.append(y[j])
            j += 1
    return sonuc + x[i:] + y[j:]

def sirala(a):
    if len(a) <= 1:
        return a
    orta = len(a) // 2
    return birlestir(sirala(a[:orta]), sirala(a[orta:]))
"""),
("Hızlı sıralama", N2, """
def hizli(a):
    if len(a) <= 1:
        return a
    p = a[0]
    kucuk = [x for x in a[1:] if x < p]
    buyuk = [x for x in a[1:] if x >= p]
    return hizli(kucuk) + [p] + hizli(buyuk)
"""),
("Hazır sıralama", NLOGN, """
def ortanca(a):
    b = sorted(a)
    return b[len(b) // 2]
"""),
("Fibonacci (özyinelemeli)", ustel(2), """
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
"""),
("Fibonacci (önbellekli)", N, """
from functools import lru_cache

@lru_cache(None)
def fib(n):
    if n < 2:
        return n
    return fib(n - 1) + fib(n - 2)
"""),
("Faktöriyel", N, """
def faktoriyel(n):
    if n <= 1:
        return 1
    return n * faktoriyel(n - 1)
"""),
("Hızlı üs alma", LOG, """
def us(x, n):
    if n == 0:
        return 1
    y = us(x, n // 2)
    return y * y * x if n % 2 else y * y
"""),
("Öklid (EBOB)", LOG, """
def ebob(a, b):
    while b:
        a, b = b, a % b
    return a
"""),
("Asal kontrolü", KOK, """
def asal(n):
    i = 2
    while i * i <= n:
        if n % i == 0:
            return False
        i += 1
    return n > 1
"""),
("Matris çarpımı", N3, """
def carp(a, b):
    n = len(a)
    c = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            for k in range(n):
                c[i][j] += a[i][k] * b[k][j]
    return c
"""),
("Tekrar var mı (liste)", N2, """
def tekrar(a):
    gorulen = []
    for x in a:
        if x in gorulen:
            return True
        gorulen.append(x)
    return False
"""),
("Tekrar var mı (küme)", N, """
def tekrar(a):
    gorulen = set()
    for x in a:
        if x in gorulen:
            return True
        gorulen.add(x)
    return False
"""),
("İki gösterge", N, """
def iki_toplam(a, hedef):
    i, j = 0, len(a) - 1
    while i < j:
        t = a[i] + a[j]
        if t == hedef:
            return i, j
        if t < hedef:
            i += 1
        else:
            j -= 1
    return None
"""),
("Kayan pencere", N, """
def en_kisa(a, hedef):
    sol = toplam = 0
    en_iyi = len(a) + 1
    for sag in range(len(a)):
        toplam += a[sag]
        while toplam >= hedef and sol <= sag:
            en_iyi = min(en_iyi, sag - sol + 1)
            toplam -= a[sol]
            sol += 1
    return en_iyi
"""),
("Sonraki büyük eleman (yığın)", N, """
def sonraki_buyuk(a):
    sonuc = [-1] * len(a)
    yigin = []
    for i in range(len(a)):
        while yigin and a[yigin[-1]] < a[i]:
            sonuc[yigin.pop()] = a[i]
        yigin.append(i)
    return sonuc
"""),
("Permütasyonlar", FAKT, """
def say(kalan):
    if not kalan:
        return 1
    toplam = 0
    for i in range(len(kalan)):
        toplam += say(kalan[:i] + kalan[i + 1:])
    return toplam
"""),
("Hanoi kuleleri", ustel(2), """
def hanoi(n):
    if n == 0:
        return 0
    return hanoi(n - 1) + 1 + hanoi(n - 1)
"""),
("Üçlü toplam", N3, """
def uclu(a):
    n, adet = len(a), 0
    for i in range(n):
        for j in range(i + 1, n):
            for k in range(j + 1, n):
                if a[i] + a[j] + a[k] == 0:
                    adet += 1
    return adet
"""),
("Bölen sayıları (harmonik)", NLOGN, """
def bolenler(n):
    d = [0] * (n + 1)
    for i in range(1, n + 1):
        for j in range(i, n + 1, i):
            d[j] += 1
    return d
"""),
("Sırt çantası (tablo)", N2, """
def canta(agirlik, deger, W):
    t = [0] * (W + 1)
    for i in range(len(agirlik)):
        for w in range(W, agirlik[i] - 1, -1):
            t[w] = max(t[w], t[w - agirlik[i]] + deger[i])
    return t[W]
"""),
("En uzun ortak dizi (önbellekli)", N2, """
def lcs(s, t):
    memo = {}
    def coz(i, j):
        if i == len(s) or j == len(t):
            return 0
        if (i, j) in memo:
            return memo[(i, j)]
        if s[i] == t[j]:
            r = 1 + coz(i + 1, j + 1)
        else:
            r = max(coz(i + 1, j), coz(i, j + 1))
        memo[(i, j)] = r
        return r
    return coz(0, 0)
"""),
("Heap ile en büyük k", NLOGN, """
import heapq

def en_buyukler(a, k):
    h = []
    for x in a:
        heapq.heappush(h, x)
        if len(h) > k:
            heapq.heappop(h)
    return h
"""),
("pop(0) ile kuyruk", N2, """
def bosalt(a):
    toplam = 0
    while a:
        toplam += a.pop(0)
    return toplam
"""),
("Basamak toplamı", LOG, """
def basamak(n):
    t = 0
    while n > 0:
        t += n % 10
        n //= 10
    return t
"""),
("Karatsuba bağıntısı", Maliyet(us=1.584962500721156), """
def karatsuba(n):
    if n <= 1:
        return 1
    return karatsuba(n // 2) + karatsuba(n // 2) + karatsuba(n // 2)
"""),
("İkililer (combinations)", N2, """
from itertools import combinations

def ikili_say(a):
    adet = 0
    for x, y in combinations(a, 2):
        if x + y == 0:
            adet += 1
    return adet
"""),
# --- aracın zorlandığı örnekler ---
("Azalan iş (geometrik toplam)", N, """
def azalan(n):
    adim = 0
    while n > 0:
        for _ in range(n):
            adim += 1
        n //= 2
    return adim
"""),
("Aşağıdan yukarı birleştirme", NLOGN, """
def sirala(a):
    n, genislik = len(a), 1
    while genislik < n:
        for i in range(0, n, 2 * genislik):
            a[i:i + 2 * genislik] = sorted(a[i:i + 2 * genislik])
        genislik *= 2
    return a
"""),
("Karşılıklı özyineleme", N, """
def cift(n):
    return True if n == 0 else tek(n - 1)

def tek(n):
    return False if n == 0 else cift(n - 1)
"""),
]
