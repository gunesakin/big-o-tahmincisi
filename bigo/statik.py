"""Kodu ÇALIŞTIRMADAN, soyut sözdizim ağacını (AST) gezerek karmaşıklık tahmini.

Fikir:
  * art arda gelen deyimler   -> en büyüğü baskındır
  * döngü                     -> tur sayısı x gövde
  * özyineleme                -> bağıntı kurulur (T(n) = a·T(n/b) + f) ve çözülür
Her değişken için "n cinsinden ne kadar büyük olabilir" bilgisi (boyut) taşınır.
Sonuç en kötü durum için bir üst sınır tahminidir, kesin kanıt değildir.
"""
import ast
import math
from dataclasses import dataclass, field

from .maliyet import FAKT, LOG, N, NLOGN, SABIT, Maliyet, ustel

DIZILER = {"liste", "metin", "dizi", "deque"}
DONGULER = (ast.For, ast.While)
FONK = (ast.FunctionDef, ast.AsyncFunctionDef)

# Hazır fonksiyonların maliyeti (argümanın boyutu cinsinden)
DOGRUSAL = {"sum", "min", "max", "list", "set", "tuple", "dict", "any", "all", "sorted", "Counter",
            "deque", "frozenset", "heapify", "insort", "insort_left", "insort_right", "deepcopy", "copy",
            "str", "bin", "join"}
METOT_N = {"index", "count", "remove", "insert", "reverse", "copy", "extend", "update", "join",
           "split", "replace", "find", "startswith", "union", "intersection", "difference", "strip",
           "lower", "upper"}
LOGARITMIK = {"heappush", "heappop", "heapreplace", "heappushpop", "bisect", "bisect_left", "bisect_right"}
EKLEYEN = {"append", "add", "appendleft", "insert", "push", "extend"}
CIKARAN = {"pop", "popleft", "popitem", "heappop", "remove"}


@dataclass
class Rapor:
    ad: str
    maliyet: Maliyet
    notlar: list = field(default_factory=list)      # (satır, açıklama)
    uyarilar: list = field(default_factory=list)
    baginti: str = ""
    girdi: str = ""

    @property
    def guven(self):
        return "düşük" if any(k in u for u in self.uyarilar
                              for k in ("anlaşılamadı", "kestirilemez", "desteklenmiyor")) else "normal"


def cagri_adi(c):
    if isinstance(c.func, ast.Name):
        return c.func.id
    return c.func.attr if isinstance(c.func, ast.Attribute) else ""


def sabit_sayi(d):
    if isinstance(d, ast.UnaryOp) and isinstance(d.op, ast.USub):
        v = sabit_sayi(d.operand)
        return None if v is None else -v
    if isinstance(d, ast.Constant) and isinstance(d.value, (int, float)):
        return d.value
    return None


def adlar(d):
    return {x.id for x in ast.walk(d) if isinstance(x, ast.Name)}


def gez(d, haric=None):
    """İç fonksiyonlara ve 'haric' düğümüne girmeden ağacı gezer."""
    yigin = list(d) if isinstance(d, list) else [d]
    while yigin:
        x = yigin.pop()
        if x is haric or isinstance(x, FONK + (ast.Lambda,)):
            continue
        yield x
        yigin.extend(ast.iter_child_nodes(x))


def atamalar(d, haric=None):
    """(ad, değer) ikilileri; a, b = b, a % b gibi çoklu atamaları da açar."""
    for x in gez(d, haric):
        if isinstance(x, ast.Assign):
            for h in x.targets:
                if isinstance(h, ast.Name):
                    yield h.id, x.value
                elif isinstance(h, ast.Tuple):
                    ayni = isinstance(x.value, ast.Tuple) and len(x.value.elts) == len(h.elts)
                    for i, e in enumerate(h.elts):
                        if isinstance(e, ast.Name):
                            yield e.id, x.value.elts[i] if ayni else x.value
        elif isinstance(x, ast.AnnAssign) and x.value and isinstance(x.target, ast.Name):
            yield x.target.id, x.value


def bolme_mi(d):
    return isinstance(d, ast.BinOp) and (
        isinstance(d.op, (ast.FloorDiv, ast.Div)) and (sabit_sayi(d.right) or 0) >= 2
        or isinstance(d.op, ast.RShift) and (sabit_sayi(d.right) or 0) >= 1)


def orta_adlari(govde):
    """mid = (lo + hi) // 2 gibi, bir aralığı ortadan bölen değişkenler."""
    return {ad for ad, v in atamalar(govde)
            if any(bolme_mi(x) and (len(adlar(x.left)) >= 2 or "len" in adlar(x.left)) for x in ast.walk(v))}


class Cozumleyici:
    def __init__(self, kod):
        self.agac = ast.parse(kod)
        self.fonk = {}
        for d in self.agac.body:
            for f in ([d] if isinstance(d, FONK) else d.body if isinstance(d, ast.ClassDef) else []):
                if isinstance(f, FONK):
                    self.fonk[f.name] = f
        self.raporlar, self.aktif = {}, set()

    def analiz(self, ad):
        if ad not in self.raporlar:
            self.aktif.add(ad)
            try:
                self.raporlar[ad] = FonksiyonAnalizi(self, self.fonk[ad]).calistir()
            finally:
                self.aktif.discard(ad)
        return self.raporlar[ad]


class FonksiyonAnalizi:
    def __init__(self, ust, dugum, dis=None):
        self.ust, self.d = ust, dugum
        self.ic = dict(dis.ic) if dis else {}                 # iç fonksiyonlar
        self.boyutlar = dict(dis.boyutlar) if dis else {}
        self.turler = dict(dis.turler) if dis else {}
        self.elemanlar = dict(dis.elemanlar) if dis else {}   # kap -> eleman boyutu
        self.ifade = {}                                       # ad -> son atanan ifade
        self.dongu_hedefi = {}                                # for x in ... -> iter ifadesi
        self.turlar = {}                                      # döngü düğümü -> tur sayısı
        self.carpan = SABIT                                   # içinde bulunulan döngülerin çarpımı
        self.cerceveler = []                                  # (döngü, itfa edilmiş toplam maliyetler)
        self.rapor = Rapor(dugum.name, SABIT)
        self.orta = orta_adlari(dugum.body)
        a = dugum.args
        self.parametreler = [p.arg for p in a.posonlyargs + a.args + a.kwonlyargs if p.arg not in ("self", "cls")]
        for p in a.posonlyargs + a.args + a.kwonlyargs:
            self.boyutlar[p.arg] = N
            self.elemanlar[p.arg] = N
            self.turler[p.arg] = self.parametre_turu(p)

    # ---------- genel ----------
    def not_dus(self, d, metin):
        if (d.lineno, metin) not in self.rapor.notlar:
            self.rapor.notlar.append((d.lineno, metin))

    def uyar(self, metin):
        if metin not in self.rapor.uyarilar:
            self.rapor.uyarilar.append(metin)

    def parametre_turu(self, p):
        t = ast.unparse(p.annotation).lower() if p.annotation else ""
        for anahtar, tur in (("dict", "sozluk"), ("set", "kume"), ("list", "liste"), ("str", "metin"), ("int", "sayi")):
            if t.startswith(anahtar):
                return tur
        sayi = False
        for x in ast.walk(self.d):
            if isinstance(x, ast.Subscript) and isinstance(x.value, ast.Name) and x.value.id == p.arg:
                return "dizi"
            if isinstance(x, (ast.For, ast.comprehension)) and isinstance(x.iter, ast.Name) and x.iter.id == p.arg:
                return "dizi"
            if isinstance(x, ast.Compare) and isinstance(x.ops[0], (ast.In, ast.NotIn)) \
                    and isinstance(x.comparators[0], ast.Name) and x.comparators[0].id == p.arg:
                return "dizi"
            if isinstance(x, ast.Call) and cagri_adi(x) in ("len", "sorted", "sum", "enumerate", "set", "list", "Counter") \
                    and x.args and isinstance(x.args[0], ast.Name) and x.args[0].id == p.arg:
                return "dizi"
            if isinstance(x, ast.Call) and (
                    isinstance(x.func, ast.Attribute) and isinstance(x.func.value, ast.Name) and x.func.value.id == p.arg
                    and x.func.attr in METOT_N | EKLEYEN | CIKARAN | {"sort"}
                    or cagri_adi(x) in ("combinations", "permutations", "zip", "heapify", "deque", "map", "reversed")
                    and p.arg in {y.id for y in x.args if isinstance(y, ast.Name)}):
                return "dizi"
            if isinstance(x, (ast.BinOp, ast.Compare, ast.AugAssign)) or \
                    isinstance(x, ast.Call) and cagri_adi(x) == "range":
                sayi = sayi or p.arg in {c.id for c in ast.iter_child_nodes(x) if isinstance(c, ast.Name)}
        return "sayi" if sayi else "?"

    def calistir(self):
        is_yuku = self.blok(self.d.body)
        self.rapor.maliyet = self.ozyineleme(is_yuku)
        self.rapor.notlar.sort()
        return self.rapor

    # ---------- deyimler ----------
    def blok(self, deyimler):
        return max((self.deyim(s) for s in deyimler), default=SABIT)

    def deyim(self, s):
        if isinstance(s, FONK):
            self.ic[s.name] = s
            return SABIT
        if isinstance(s, (ast.For, ast.AsyncFor)):
            return self.for_dongusu(s)
        if isinstance(s, ast.While):
            return self.while_dongusu(s)
        if isinstance(s, ast.If):
            return max(self.gider(s.test), self.blok(s.body), self.blok(s.orelse))
        if isinstance(s, (ast.With, ast.AsyncWith)):
            return max([self.gider(i.context_expr) for i in s.items] + [self.blok(s.body)])
        if isinstance(s, ast.Try):
            return max([self.blok(s.body), self.blok(s.orelse), self.blok(s.finalbody)]
                       + [self.blok(h.body) for h in s.handlers])
        if isinstance(s, (ast.Assign, ast.AnnAssign)):
            return self.atama(s)
        if isinstance(s, ast.AugAssign):
            return self.artirma(s)
        return max((self.gider(x) for x in ast.iter_child_nodes(s) if isinstance(x, ast.expr)), default=SABIT)

    def atama(self, s):
        if s.value is None:
            return SABIT
        g = self.gider(s.value)
        yeni = [(ad, v, self.boyut(v), self.tur(v), self.eleman(v)) for ad, v in atamalar(s)]
        for ad, v, b, t, e in yeni:
            self.boyutlar[ad], self.turler[ad], self.elemanlar[ad], self.ifade[ad] = b, t, e, v
        for h in (s.targets if isinstance(s, ast.Assign) else [s.target]):
            if isinstance(h, ast.Subscript):
                g = max(g, self.gider(h))
                if isinstance(h.value, ast.Name) and self.turler.get(h.value.id) == "sozluk":
                    self.buyut(h.value.id, SABIT)
        return g

    def artirma(self, s):
        g = self.gider(s.value)
        if isinstance(s.target, ast.Name):
            ad, b = s.target.id, self.boyut(s.value)
            if self.turler.get(ad) == "liste":
                g = max(g, b)
            if isinstance(s.op, ast.Add):
                self.buyut(ad, b)
        return g

    def buyut(self, ad, miktar):
        """Döngü içinde büyüyen değişken: en fazla (tur sayısı x eklenen) kadar olur."""
        self.boyutlar[ad] = max(self.boyutlar.get(ad, SABIT), self.carpan * miktar)

    # ---------- döngüler ----------
    def dongu(self, s, tur, govde, aciklama, itfa=False):
        """tur x govde(); itfa=True ise toplam maliyet dıştaki döngüyle çarpılmaz."""
        eski = self.carpan
        self.carpan = tur if itfa else eski * tur
        self.cerceveler.append((s, []))
        # Gövdede eleman eklenen kaplar döngü ilerledikçe büyür; gövdeyi son boyutlarıyla değerlendir.
        sifirlanan = {ad for ad, _ in atamalar(s.body)}
        for x in gez(s.body):
            if isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute) and x.func.attr in EKLEYEN \
                    and isinstance(x.func.value, ast.Name) and x.func.value.id not in sifirlanan:
                self.buyut(x.func.value.id, SABIT)
        ic = govde()
        toplamlar = self.cerceveler.pop()[1]
        self.carpan = eski
        self.turlar[id(s)] = tur
        toplam = max([tur, tur * ic] + toplamlar)
        kez = "sabit sayıda" if tur == SABIT else f"{str(tur)[2:-1]} kez"
        if itfa:
            self.not_dus(s, f"{aciklama}: dıştaki döngünün TÜM turlarında toplam {kez} döner")
            self.cerceveler[-1][1].append(toplam)
            return SABIT
        self.not_dus(s, f"{aciklama}: {kez} döner")
        return toplam

    def for_dongusu(self, s):
        g = self.gider(s.iter)
        tur, itfa = self.tur_sayisi(s.iter), False
        if isinstance(s.iter, ast.Call) and cagri_adi(s.iter) == "range" and len(s.iter.args) == 3 and self.cerceveler:
            dis = self.cerceveler[-1][0]
            if isinstance(dis, ast.For) and isinstance(dis.target, ast.Name) \
                    and ast.dump(s.iter.args[2]) == ast.dump(ast.Name(dis.target.id, ast.Load())) \
                    and isinstance(dis.iter, ast.Call) and cagri_adi(dis.iter) == "range":
                tur, itfa = tur * LOG, True   # n/1 + n/2 + n/3 + ... = n log n (harmonik toplam)
        self.hedef_ata(s.target, s.iter)
        toplam = self.dongu(s, tur, lambda: self.blok(s.body), "for döngüsü", itfa)
        return max(g, toplam, self.blok(s.orelse))

    def hedef_ata(self, hedef, it):
        ad = cagri_adi(it) if isinstance(it, ast.Call) else ""
        if isinstance(hedef, ast.Tuple):
            ic = it.args[0] if ad == "enumerate" and it.args else it
            for i, h in enumerate(hedef.elts):
                if ad == "enumerate" and i == 0 and isinstance(h, ast.Name):
                    self.boyutlar[h.id], self.turler[h.id] = self.tur_sayisi(it), "sayi"
                else:
                    self.hedef_ata(h, ic)
        elif isinstance(hedef, ast.Name):
            self.boyutlar[hedef.id] = max(map(self.boyut, it.args), default=SABIT) if ad == "range" else self.eleman(it)
            self.elemanlar[hedef.id] = self.boyutlar[hedef.id]
            self.turler[hedef.id] = "sayi" if ad == "range" else "?"
            self.dongu_hedefi[hedef.id] = it
            self.ifade.pop(hedef.id, None)

    def tur_sayisi(self, it):
        if isinstance(it, ast.Call) and cagri_adi(it) == "range" and it.args:
            a = it.args
            if len(a) >= 2 and isinstance(a[1], ast.BinOp) and isinstance(a[1].op, ast.Add) \
                    and ast.dump(a[1].left) == ast.dump(a[0]) and self.boyut(a[1].right) == SABIT:
                return SABIT   # range(i, i + 3)
            return max(map(self.boyut, a[:2]))
        return self.boyut(it)

    def guncellemeler(self, s):
        """Döngü gövdesindeki değişkenlerin nasıl değiştiği: ad -> {(tür, yön)}"""
        g = {}
        orta = orta_adlari(s.body)

        def ekle(ad, tur, yon=0):
            g.setdefault(ad, set()).add((tur, yon))
        for x in gez(s.body):
            if isinstance(x, ast.AugAssign) and isinstance(x.target, ast.Name):
                ad = x.target.id
                if isinstance(x.op, (ast.Add, ast.Sub)):
                    ekle(ad, "dogrusal" if sabit_sayi(x.value) is not None else "degisken", 1 if isinstance(x.op, ast.Add) else -1)
                elif isinstance(x.op, (ast.Mult, ast.LShift)):
                    ekle(ad, "geometrik", 1)
                elif isinstance(x.op, (ast.FloorDiv, ast.Div, ast.RShift, ast.Mod)):
                    ekle(ad, "geometrik", -1)
            elif isinstance(x, ast.Call) and cagri_adi(x) in CIKARAN:
                kap = x.func.value if isinstance(x.func, ast.Attribute) and cagri_adi(x) != "heappop" else x.args[0] if x.args else None
                if isinstance(kap, ast.Name):
                    ekle(kap.id, "bosalt", -1)
        for ad, v in atamalar(s.body):
            if isinstance(v, ast.Constant):
                ekle(ad, "bayrak" if isinstance(v.value, bool) else "sifirla")
            elif isinstance(v, ast.BinOp) and isinstance(v.op, ast.Mod):
                ekle(ad, "geometrik", -1)
            elif ad not in orta and adlar(v) & orta and not isinstance(v, (ast.Subscript, ast.Call)):
                ekle(ad, "geometrik")
            elif isinstance(v, ast.BinOp) and ad in adlar(v):
                if bolme_mi(v):
                    ekle(ad, "geometrik", -1)
                elif isinstance(v.op, (ast.Mult, ast.LShift)) or any(
                        isinstance(y, ast.BinOp) and isinstance(y.op, ast.Mult) and ad in adlar(y) for y in ast.walk(v)):
                    ekle(ad, "geometrik", 1)
                elif isinstance(v.op, (ast.Add, ast.Sub)):
                    ekle(ad, "dogrusal", 1 if isinstance(v.op, ast.Add) else -1)
            elif isinstance(v, ast.Attribute) and ad in adlar(v):
                ekle(ad, "baglanti")
        return g

    def while_dongusu(self, s):
        g = self.gider(s.test)
        guncel = self.guncellemeler(s)
        kosul = adlar(s.test)
        adaylar = []
        for ad in sorted(kosul & set(guncel) or (set(guncel) if not kosul else set())):
            turler = {t for t, _ in guncel[ad]}
            yonler = {y for t, y in guncel[ad] if t == "geometrik"}
            if {1, -1} <= yonler:
                self.uyar(f"{s.lineno}. satır: '{ad}' hem katlanıp hem bölünüyor, tur sayısı kestirilemez (Collatz gibi).")
            elif "geometrik" in turler:
                adaylar.append((LOG, ad, "geometrik"))
            elif "bosalt" in turler:
                buyuyor = any(isinstance(x, ast.Call) and cagri_adi(x) in EKLEYEN | {"heappush"} and ad in adlar(x) for x in gez(s.body))
                adaylar.append((max(self.boyutlar.get(ad, N), N if buyuyor else SABIT), ad, "bosalt"))
            elif turler & {"dogrusal", "degisken"}:
                adaylar.append((self.mesafe(s.test, ad), ad, "dogrusal" if "dogrusal" in turler else "degisken"))
            elif turler & {"baglanti", "bayrak"}:
                adaylar.append((N, ad, "baglanti"))
        if adaylar:
            tur, surucu, tip = min(adaylar)
        else:
            tur, surucu, tip = N, None, None
            self.uyar(f"{s.lineno}. satırdaki while döngüsünün tur sayısı anlaşılamadı, n varsayıldı.")
        if tip == "degisken":   # kayan pencere: koşuldaki toplam değil, dizinin göstergesi ilerler
            for ad, u in guncel.items():
                indeks = any(isinstance(x, ast.Subscript) and ad in adlar(x.slice) for x in gez(s.body))
                if ad not in kosul and indeks and {t for t, _ in u} == {"dogrusal"}:
                    surucu, tip = ad, "dogrusal"
        if surucu and tip in ("dogrusal", "geometrik"):
            self.boyutlar[surucu] = max(self.boyutlar.get(surucu, SABIT), self.sinir(s.test, surucu))
        itfa = tip in ("dogrusal", "bosalt") and self.itfa_mi(s, surucu)
        toplam = self.dongu(s, tur, lambda: max(self.blok(s.body), g), "while döngüsü", itfa)
        return max(g, toplam, self.blok(s.orelse))

    def sinir(self, test, ad):
        """Koşulda değişkenin karşılaştırıldığı tarafın boyutu."""
        return max([self.boyut(t) for c in ast.walk(test) if isinstance(c, ast.Compare)
                    for t in [c.left] + c.comparators if ad in adlar(c) and ad not in adlar(t)] + [SABIT])

    def mesafe(self, test, ad):
        """Sayacın sınıra varmak için alacağı yol. while i*i <= n ise √n."""
        k = 1
        for x in ast.walk(test):
            if isinstance(x, ast.BinOp) and ad in adlar(x):
                if isinstance(x.op, ast.Mult) and ad in adlar(x.left) and ad in adlar(x.right):
                    k = 2
                elif isinstance(x.op, ast.Pow):
                    k = sabit_sayi(x.right) or 1
        return max(self.boyutlar.get(ad, SABIT), self.sinir(test, ad).kuvvet(1 / k))

    def itfa_mi(self, s, ad):
        """Sayaç dıştaki döngüde başa sarılmıyorsa toplam ilerlemesi sınırlıdır (iki gösterge)."""
        if not self.cerceveler:
            return False
        dis = self.cerceveler[-1][0]
        if isinstance(dis, ast.For) and ad in adlar(dis.target):
            return False
        if any(a == ad for a, _ in atamalar(dis.body, haric=s)):
            return False
        return not any(isinstance(x, ast.AugAssign) and isinstance(x.target, ast.Name) and x.target.id == ad
                       and sabit_sayi(x.value) is None for x in gez(dis.body, haric=s))

    # ---------- ifadelerin maliyeti ----------
    def gider(self, e):
        if e is None or isinstance(e, (ast.Constant, ast.Name, ast.Lambda)):
            return SABIT
        if isinstance(e, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            eski, tur, g = self.carpan, SABIT, SABIT
            for c in e.generators:
                g = max(g, tur * self.gider(c.iter))
                tur = tur * self.tur_sayisi(c.iter)
                self.hedef_ata(c.target, c.iter)
                self.carpan = eski * tur
                g = max([g, tur] + [tur * self.gider(k) for k in c.ifs])
            self.turlar[id(e)] = tur
            for x in ([e.key, e.value] if isinstance(e, ast.DictComp) else [e.elt]):
                g = max(g, tur * self.gider(x))
            self.carpan = eski
            if tur != SABIT:
                self.not_dus(e, f"üreteç/liste kurma: {str(tur)[2:-1]} eleman")
            return g
        g = max((self.gider(x) for x in ast.iter_child_nodes(e) if isinstance(x, ast.expr)), default=SABIT)
        kendi, aciklama = SABIT, ""
        if isinstance(e, ast.Call):
            kendi, aciklama = self.cagri(e)
        elif isinstance(e, ast.Subscript) and isinstance(e.slice, ast.Slice):
            kendi, aciklama = self.boyut(e), "dilimleme kopya çıkarır"
        elif isinstance(e, ast.BinOp) and isinstance(e.op, (ast.Add, ast.Mult)) and self.tur(e) in DIZILER:
            kendi, aciklama = self.boyut(e), "yeni dizi oluşturur"
        elif isinstance(e, ast.Compare) and isinstance(e.ops[0], (ast.In, ast.NotIn)):
            sag = e.comparators[0]
            if self.tur(sag) in DIZILER:
                kendi, aciklama = self.boyut(sag), "'in' listeyi baştan sona arar"
        if kendi != SABIT:
            self.not_dus(e, f"{aciklama}: {kendi}")
        return max(g, kendi)

    def cagri(self, c):
        ad = cagri_adi(c)
        ilk = self.boyut(c.args[0]) if c.args else SABIT
        if ad == self.d.name:
            return SABIT, ""       # özyineleme ayrıca çözülür
        if isinstance(c.func, ast.Name) or isinstance(c.func.value, ast.Name) and c.func.value.id == "self":
            if ad in self.ic or ad in self.ust.fonk:
                boy = max((self.boyut(a) for a in c.args), default=SABIT)
                return self.yardimci(ad).yerine(N if ad in self.ic else boy), f"{ad}() çağrısı"
        if isinstance(c.func, ast.Attribute):
            kap = c.func.value
            kap_ad = kap.id if isinstance(kap, ast.Name) else None
            if ad in EKLEYEN and kap_ad and c.args:
                self.buyut(kap_ad, ilk if ad == "extend" else SABIT)
                self.elemanlar[kap_ad] = max(self.elemanlar.get(kap_ad, SABIT), self.boyut(c.args[-1]))
            if ad == "sort":
                return self.boyut(kap) * LOG if self.boyut(kap) != SABIT else SABIT, "sıralama"
            if ad == "pop" and c.args and self.tur(kap) in DIZILER and sabit_sayi(c.args[0]) == 0:
                return self.boyut(kap), "pop(0) kalanları kaydırır"
            if ad in METOT_N and self.tur(kap) in DIZILER:
                return max(ilk if ad in ("extend", "join") else self.boyut(kap), SABIT), f".{ad}()"
        if ad == "sorted":
            return (ilk * LOG if ilk != SABIT else SABIT), "sıralama"
        if ad in ("min", "max") and len(c.args) > 1:
            return SABIT, ""
        if ad in ("str", "bin") and self.tur(c.args[0] if c.args else None) == "sayi":
            return (LOG if ilk != SABIT else SABIT), "sayının basamakları"
        if ad in LOGARITMIK:
            if ad == "heappush" and isinstance(c.args[0], ast.Name):
                self.buyut(c.args[0].id, SABIT)
                ilk = self.boyut(c.args[0])
            return (LOG if ilk != SABIT else SABIT), f"{ad}()"
        if ad in DOGRUSAL:
            # sum(x for ...) içindeki üreteç zaten sayıldı
            return (SABIT if c.args and isinstance(c.args[0], ast.GeneratorExp) else ilk), f"{ad}()"
        return SABIT, ""

    def yardimci(self, ad):
        if ad in self.ic:
            if ad in self.ust.aktif:
                return SABIT
            self.ust.aktif.add(ad)
            try:
                r = FonksiyonAnalizi(self.ust, self.ic[ad], self).calistir()
            finally:
                self.ust.aktif.discard(ad)
        elif ad in self.ust.aktif:
            self.uyar(f"{self.d.name} ile {ad} birbirini çağırıyor; karşılıklı özyineleme desteklenmiyor.")
            return SABIT
        else:
            return self.ust.analiz(ad).maliyet
        for nt in r.notlar:
            if nt not in self.rapor.notlar:
                self.rapor.notlar.append(nt)
        for u in r.uyarilar:
            self.uyar(u)
        self.rapor.baginti = self.rapor.baginti or r.baginti
        return r.maliyet

    # ---------- boyut, tür, eleman ----------
    def boyut(self, e):
        """İfadenin değeri (sayıysa) ya da uzunluğu (diziyse) n cinsinden ne kadar büyük olabilir?"""
        if isinstance(e, ast.Name):
            return self.boyutlar.get(e.id, SABIT)
        if isinstance(e, ast.BinOp):
            sol, sag = self.boyut(e.left), self.boyut(e.right)
            if isinstance(e.op, ast.Mult):
                return sol * sag
            if isinstance(e.op, ast.Mod):
                return sag
            if isinstance(e.op, (ast.FloorDiv, ast.Div, ast.RShift)):
                return sol
            if isinstance(e.op, (ast.Pow, ast.LShift)):
                k = sabit_sayi(e.right)
                if k is not None:
                    return sol.kuvvet(k) if isinstance(e.op, ast.Pow) else sol
                return ustel(sabit_sayi(e.left) if isinstance(e.op, ast.Pow) and (sabit_sayi(e.left) or 0) > 1 else 2) \
                    if sag != SABIT else sol
            return max(sol, sag)
        if isinstance(e, ast.UnaryOp):
            return self.boyut(e.operand)
        if isinstance(e, ast.IfExp):
            return max(self.boyut(e.body), self.boyut(e.orelse))
        if isinstance(e, ast.BoolOp):
            return max(map(self.boyut, e.values))
        if isinstance(e, ast.Subscript):
            if isinstance(e.slice, ast.Slice):
                ust = sabit_sayi(e.slice.upper) if e.slice.upper else None
                return SABIT if ust is not None and ust >= 0 else self.boyut(e.value)
            return self.eleman(e.value)
        if isinstance(e, ast.Attribute):
            return self.boyut(e.value)
        if isinstance(e, (ast.List, ast.Tuple, ast.Set)):
            return max((self.boyut(x.value) for x in e.elts if isinstance(x, ast.Starred)), default=SABIT)
        if isinstance(e, (ast.ListComp, ast.SetComp, ast.GeneratorExp, ast.DictComp)):
            t = SABIT
            for c in e.generators:
                t = t * self.tur_sayisi(c.iter)
            return t
        if isinstance(e, ast.Call):
            return self.cagri_boyutu(e)
        return SABIT

    def cagri_boyutu(self, c):
        ad = cagri_adi(c)
        b = [self.boyut(a) for a in c.args]
        if ad == "range":
            return self.tur_sayisi(c)
        if ad in ("sqrt", "isqrt"):
            return b[0].kuvvet(.5)
        if ad in ("log", "log2", "log10", "bit_length"):
            return LOG
        if ad in ("str", "bin") and c.args and self.tur(c.args[0]) == "sayi":
            return LOG if b[0] != SABIT else SABIT
        if ad == "permutations":
            return FAKT
        if ad == "combinations":
            k = sabit_sayi(c.args[1]) if len(c.args) > 1 else None
            return b[0].kuvvet(k) if k is not None else ustel(2)
        if ad in ("min", "zip") and len(b) > 1:
            return min(b)
        if ad == "deque" and c.args:
            return b[0]
        if isinstance(c.func, ast.Attribute) and ad in ("items", "keys", "values", "copy", "split", "strip", "lower", "upper"):
            return self.boyut(c.func.value)
        if isinstance(c.func, ast.Attribute) and ad in ("pop", "popleft", "get"):
            return self.eleman(c.func.value)
        return max(b, default=SABIT)

    def eleman(self, e):
        """Bir kabın elemanlarının boyutu: matrisin satırı n, sayı listesinin elemanı sabit olabilir."""
        if isinstance(e, ast.Name):
            return self.elemanlar.get(e.id, SABIT)
        if isinstance(e, (ast.ListComp, ast.GeneratorExp, ast.SetComp)):
            return self.boyut(e.elt)
        if isinstance(e, (ast.List, ast.Tuple, ast.Set)):
            return max(map(self.boyut, e.elts), default=SABIT)
        if isinstance(e, ast.BinOp):
            return max(self.eleman(e.left), self.eleman(e.right))
        if isinstance(e, (ast.Subscript, ast.Attribute)):
            return self.eleman(e.value)
        if isinstance(e, ast.Call):
            if cagri_adi(e) in ("permutations", "combinations"):
                return N
            alt = list(e.args) + ([e.func.value] if isinstance(e.func, ast.Attribute) else [])
            return max(map(self.eleman, alt), default=SABIT)
        return SABIT

    def tur(self, e):
        if isinstance(e, ast.Name):
            return self.turler.get(e.id, "?")
        if isinstance(e, (ast.List, ast.ListComp)):
            return "liste"
        if isinstance(e, (ast.Set, ast.SetComp)):
            return "kume"
        if isinstance(e, (ast.Dict, ast.DictComp)):
            return "sozluk"
        if isinstance(e, ast.JoinedStr):
            return "metin"
        if isinstance(e, ast.Constant):
            return "metin" if isinstance(e.value, str) else "sayi"
        if isinstance(e, ast.BinOp):
            t = {self.tur(e.left), self.tur(e.right)}
            return next((x for x in ("liste", "metin", "dizi") if x in t), "sayi")
        if isinstance(e, ast.Subscript):
            return self.tur(e.value) if isinstance(e.slice, ast.Slice) else "?"
        if isinstance(e, ast.Call):
            return {"list": "liste", "sorted": "liste", "set": "kume", "frozenset": "kume", "dict": "sozluk",
                    "defaultdict": "sozluk", "Counter": "sozluk", "deque": "deque", "str": "metin", "bin": "metin",
                    "len": "sayi", "int": "sayi", "sum": "sayi", "abs": "sayi"}.get(cagri_adi(e), "?")
        return "?"

    # ---------- özyineleme ----------
    def oz_cagrilar(self, d):
        """En kötü yolda yapılan öz çağrılar: [(çağrı, kaç kez)]. if/else dalları birbirini dışlar."""
        if isinstance(d, list):
            c = []
            for i, s in enumerate(d):
                if isinstance(s, ast.If):
                    c += self.oz_cagrilar(s.test)
                    a, b = self.oz_cagrilar(s.body), self.oz_cagrilar(s.orelse)
                    if s.body and isinstance(s.body[-1], (ast.Return, ast.Raise, ast.Continue)) and not s.orelse:
                        return c + self.fazla(a, self.oz_cagrilar(d[i + 1:]))
                    c += self.fazla(a, b)
                else:
                    c += self.oz_cagrilar(s)
                    if isinstance(s, ast.Return):
                        break
            return c
        if isinstance(d, FONK + (ast.Lambda,)):
            return []
        if isinstance(d, ast.IfExp):
            return self.oz_cagrilar(d.test) + self.fazla(self.oz_cagrilar(d.body), self.oz_cagrilar(d.orelse))
        if isinstance(d, DONGULER + (ast.ListComp, ast.GeneratorExp, ast.SetComp, ast.DictComp)):
            ic = self.oz_cagrilar(d.body) if isinstance(d, DONGULER) else \
                [y for x in ast.iter_child_nodes(d) for y in self.oz_cagrilar(x)]
            tur = self.turlar.get(id(d), N)
            kac = 1
            if tur == SABIT and isinstance(d, ast.For) and isinstance(d.iter, ast.Call) and len(d.iter.args) == 1:
                kac = int(sabit_sayi(d.iter.args[0]) or 1)
            return [(c, m * tur) for c, m in ic] * kac
        c = [(d, SABIT)] if isinstance(d, ast.Call) and cagri_adi(d) == self.d.name else []
        for _, deger in ast.iter_fields(d):
            if isinstance(deger, list) and deger and isinstance(deger[0], ast.stmt):
                c += self.oz_cagrilar(deger)
            else:
                for x in (deger if isinstance(deger, list) else [deger]):
                    if isinstance(x, ast.AST):
                        c += self.oz_cagrilar(x)
        return c

    @staticmethod
    def fazla(a, b):
        return max(a, b, key=lambda x: (max((m for _, m in x), default=SABIT), len(x)))

    def kuculme(self, arg, derinlik=0):
        """Öz çağrıda argüman nasıl küçülüyor: ('bol', k), ('cikar', k), ('parca', 1) ya da None"""
        if isinstance(arg, ast.Name) and arg.id in self.orta or \
                isinstance(arg, (ast.BinOp, ast.Subscript)) and adlar(arg.slice if isinstance(arg, ast.Subscript) else arg) & self.orta:
            return "bol", 2
        if isinstance(arg, ast.Name):
            if arg.id in self.dongu_hedefi:
                return "parca", 1
            if arg.id in self.ifade and derinlik < 3:
                v = self.ifade[arg.id]
                if isinstance(v, ast.Call) and cagri_adi(v) not in DOGRUSAL | {"len"}:
                    return "parca", 1
                return self.kuculme(v, derinlik + 1)
            return None
        if isinstance(arg, ast.Attribute):
            return "parca", 1
        if isinstance(arg, ast.ListComp):
            return ("parca", 1) if any(c.ifs for c in arg.generators) else None
        if isinstance(arg, ast.Subscript):
            if not isinstance(arg.slice, ast.Slice):
                return "parca", 1
            sinirlar = [x for x in (arg.slice.lower, arg.slice.upper) if x is not None]
            if any(bolme_mi(y) for x in sinirlar for y in ast.walk(x)):
                return "bol", 2
            sayilar = [abs(sabit_sayi(x)) for x in sinirlar if sabit_sayi(x)]
            return ("cikar", max(1, sum(sayilar))) if sinirlar else None
        if isinstance(arg, ast.BinOp):
            if bolme_mi(arg):
                k = sabit_sayi(arg.right)
                return "bol", 2 ** k if isinstance(arg.op, ast.RShift) else k
            if isinstance(arg.op, ast.Mod):
                return "bol", 2
            if isinstance(arg.op, (ast.Add, ast.Sub)):
                yan = [x for x in (arg.left, arg.right) if isinstance(x, ast.Name) and x.id in self.ifade
                       and isinstance(self.ifade[x.id], ast.Call) and cagri_adi(self.ifade[x.id]) not in DOGRUSAL | {"len"}]
                if yan:
                    return "parca", 1
                k = sabit_sayi(arg.right)
                return "cikar", abs(k) if k else 1
        return None

    def not_defteri_mi(self):
        """Ara sonuçlar saklanıyor mu? (lru_cache, memo sözlüğü, ziyaret kümesi)"""
        if any("cache" in ast.unparse(x) for x in self.d.decorator_list):
            return True
        bakilan = {ast.dump(x.comparators[0]) for x in ast.walk(self.d) if isinstance(x, ast.Compare)
                   and isinstance(x.ops[0], (ast.In, ast.NotIn))}
        yazilan, silinen = set(), set()
        for x in ast.walk(self.d):
            if isinstance(x, ast.Subscript) and isinstance(x.ctx, ast.Store):
                yazilan.add(ast.dump(x.value))
            elif isinstance(x, ast.Call) and isinstance(x.func, ast.Attribute):
                (yazilan if x.func.attr == "add" else silinen if x.func.attr in ("remove", "discard", "pop") else set()).add(ast.dump(x.func.value))
        return bool(bakilan & yazilan - silinen)

    def ozyineleme(self, f):
        cagrilar = self.oz_cagrilar(self.d.body)
        if not cagrilar:
            return f
        satir = self.d
        fs = str(f)[2:-1]
        kucul, degisen = [], set()
        for c, _ in cagrilar:
            args = [(p, a) for p, a in zip(self.parametreler, c.args) if not (isinstance(a, ast.Name) and a.id == p)]
            degisen |= {p for p, a in args if self.tur(a) not in ("kume", "sozluk", "liste")}
            bulunan = [k for k in (self.kuculme(a) for _, a in args) if k]
            sira = {"bol": 0, "parca": 1, "cikar": 2}
            kucul.append(min(bulunan, key=lambda k: sira[k[0]]) if bulunan else None)

        if self.not_defteri_mi():
            durum = N.kuvvet(max(1, len(degisen)))
            self.rapor.baginti = f"{str(durum)[2:-1]} farklı durum, her biri bir kez hesaplanır, durum başına {f}"
            self.not_dus(satir, "ara sonuçlar saklanıyor, aynı durum tekrar hesaplanmaz")
            return durum * f

        if None in kucul:
            self.uyar("Öz çağrıda girdinin nasıl küçüldüğü anlaşılamadı, her adımda 1 azaldığı varsayıldı.")
            kucul = [k or ("cikar", 1) for k in kucul]
        carpan = max(m for _, m in cagrilar)
        a, turler = len(cagrilar), {t for t, _ in kucul}

        if turler == {"bol"} and carpan == SABIT:
            b = min(k for _, k in kucul)
            self.rapor.baginti = f"T(n) = {a if a > 1 else ''}T(n/{b}) + {fs}"
            self.not_dus(satir, "özyineleme (Master teoremi): " + self.rapor.baginti)
            if f.ustel_mi:
                return f
            kritik = math.log(a, b)
            if abs(f.us - kritik) < 1e-9:
                return Maliyet(us=f.us, log=f.log + 1)
            return Maliyet(us=kritik) if f.us < kritik else f
        if "parca" in turler:
            if carpan != SABIT and f == carpan:
                f = SABIT   # çocukları gezen döngü: toplamda her düğüme bir kez uğranır
            self.rapor.baginti = f"girdi parçalara ayrılıyor; en kötü durumda T(n) = T(n-1) + {str(f)[2:-1]}"
            self.not_dus(satir, "özyineleme: " + self.rapor.baginti)
            if f != SABIT:
                self.uyar("Girdi dengesiz bölünürse en kötü durum bu; dengeli bölünmede (ortalama) daha hızlıdır.")
            return N * f
        if carpan != SABIT:
            self.rapor.baginti = f"T(n) = {str(carpan)[2:-1]}·T(n-1) + {fs}"
            self.not_dus(satir, "özyineleme: " + self.rapor.baginti)
            return FAKT * self.yaprak_isi(cagrilar, f)
        k = min(k for t, k in kucul if t == "cikar")
        if a == 1:
            self.rapor.baginti = f"T(n) = T(n-{k}) + {fs}"
            self.not_dus(satir, "özyineleme: " + self.rapor.baginti)
            return N * f
        self.rapor.baginti = "T(n) = " + " + ".join(f"T(n-{k})" if t == "cikar" else f"T(n/{k})" for t, k in kucul[:4]) + f" + {fs}"
        self.not_dus(satir, "özyineleme: " + self.rapor.baginti)
        return ustel(a ** (1 / k)) * self.yaprak_isi(cagrilar, f)

    def yaprak_isi(self, cagrilar, f):
        """T(n) = 2T(n-1) + n^k bağıntısının çözümü O(2^n)'dir: toplam(k^c / 2^k) yakınsar.
        Yalnızca derine indikçe büyüyen bir liste taşınıyorsa yapraklardaki iş f kadar kalır."""
        for c, _ in cagrilar:
            for p, a in zip(self.parametreler, c.args):
                if isinstance(a, ast.BinOp) and isinstance(a.op, ast.Add) and self.tur(a) in DIZILER \
                        and any(isinstance(y, ast.Name) and y.id == p for y in (a.left, a.right)):
                    return f
        return SABIT if not f.ustel_mi else f


# ---------- dışarıya açık kısım ----------
def girdi_oner(fa):
    """Ölçüm için n cinsinden bir girdi ifadesi önerir."""
    a = fa.d.args
    zorunlu = [p.arg for p in (a.posonlyargs + a.args)[:len(a.posonlyargs + a.args) - len(a.defaults)] if p.arg not in ("self", "cls")]
    metin = ast.unparse(fa.d)
    dizi_var, graf_var, sonuc = False, False, []
    for p in zorunlu:
        t, ad = fa.parametre_turu(next(x for x in a.posonlyargs + a.args if x.arg == p)), p.lower()
        if ad in ("graf", "graph", "adj", "komsular", "komsuluk"):
            sonuc.append("graf(n)")
            graf_var = True
        elif t in ("dizi", "liste", "sozluk", "kume") or t == "metin":
            if t == "metin" or ad in ("s", "t", "metin", "text", "kelime", "string"):
                sonuc.append("metin(n)")
            elif any(isinstance(x, ast.Subscript) and isinstance(x.value, ast.Subscript) and isinstance(x.value.value, ast.Name)
                     and x.value.value.id == p for x in ast.walk(fa.d)) or ad in ("matris", "matrix", "grid"):
                sonuc.append("matris(n)")
            else:
                sonuc.append("sirali(n)" if fa.orta and "[:" not in metin else "rastgele(n)")
            dizi_var = True
        elif ad in ("lo", "low", "sol", "left", "l", "bas", "i", "start"):
            sonuc.append("0")
        elif dizi_var and ad in ("hi", "high", "sag", "right", "r", "son", "end"):
            sonuc.append("n - 1")
        elif graf_var:
            sonuc.append("0")
        elif ad == "k":
            sonuc.append("10")
        else:
            sonuc.append("-1" if dizi_var and ad in ("hedef", "target", "x", "aranan", "key", "deger", "value") else "n")
    return "(" + ", ".join(sonuc) + ("," if len(sonuc) == 1 else "") + ")"


def analiz_et(kod):
    """Koddaki her fonksiyon için Rapor döndürür: {ad: Rapor}"""
    c = Cozumleyici(kod)
    for ad in c.fonk:
        c.analiz(ad).girdi = girdi_oner(FonksiyonAnalizi(c, c.fonk[ad]))
    return c.raporlar
