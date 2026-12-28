"""Kodu ÇALIŞTIRARAK ölçüm: girdi büyüdükçe süre nasıl artıyor?

Kod ayrı bir süreçte (_isci.py) çalışır; süre dolunca süreç kapatılır.
"""
import json
import math
import os
import subprocess
import sys
from dataclasses import dataclass, field

from .maliyet import FAKT, KOK, LOG, N, NLOGN, SABIT, Maliyet, ustel

ADAYLAR = [SABIT, LOG, KOK, N, NLOGN, N.kuvvet(2), Maliyet(us=2, log=1), N.kuvvet(3), N.kuvvet(4)]


@dataclass
class Olcum:
    noktalar: list                               # [(n, saniye)]
    uyumlar: list = field(default_factory=list)  # [(Maliyet, hata, a, b)], hatası küçük olan önce
    secilen: Maliyet | None = None
    uygunlar: list = field(default_factory=list)
    hata: str = ""


def calistir(kod, ad, girdi, ustel_mi=False, sure=3.0):
    istek = json.dumps({"kod": kod, "ad": ad, "girdi": girdi, "ustel": ustel_mi, "sure": sure})
    ortam = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONHASHSEED="0")
    p = subprocess.Popen([sys.executable, os.path.join(os.path.dirname(__file__), "_isci.py")], env=ortam,
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         text=True, encoding="utf-8")
    try:
        cikti, _ = p.communicate(istek, timeout=sure + 4)
    except subprocess.TimeoutExpired:
        p.kill()
        cikti, _ = p.communicate()   # süre dolmadan yazılan noktalar yine kullanılır
        p.returncode = 0
    noktalar, hata = [], "Ölçüm süreci beklenmedik biçimde kapandı." if p.returncode > 0 else ""
    for satir in cikti.splitlines():
        try:
            v = json.loads(satir)
        except ValueError:
            continue
        if "n" in v:
            noktalar.append((v["n"], v["t"]))
        else:
            hata = v.get("hata", "")
    return noktalar, hata


def oturt(noktalar, m):
    """t ≈ a·f(n) + b için göreli en küçük kareler (a, b ≥ 0). (hata, a, b) döndürür."""
    enb = m.deger(noktalar[-1][0])
    x = [m.deger(n) / enb for n, _ in noktalar]
    y = [t for _, t in noktalar]
    w = [1 / t ** 2 for t in y]
    sw, sx, sy = sum(w), sum(a * b for a, b in zip(w, x)), sum(a * b for a, b in zip(w, y))
    sxx = sum(a * b * b for a, b in zip(w, x))
    sxy = sum(a * b * c for a, b, c in zip(w, x, y))
    det = sw * sxx - sx * sx
    a = (sw * sxy - sx * sy) / det if m != SABIT and det > 1e-12 * sw * sxx else 0.0
    b = (sy - a * sx) / sw
    if a < 0:
        a, b = 0.0, sy / sw
    if b < 0:
        a, b = sxy / sxx, 0.0
    hata = math.sqrt(sum(((t - a * f - b) / t) ** 2 for f, t in zip(x, y)) / len(y))
    return hata, a / enb, b


def sec(noktalar, ustel_mi=False, tahmin=None):
    """En iyi uyan sınıfı ve ölçümle bağdaşan diğer sınıfları bulur."""
    if not ustel_mi and noktalar[-1][1] > 50e-6:
        # Küçük n'lerde düşük dereceli terimler baskındır; eğilime büyük n'lerden bak.
        noktalar = noktalar[-10:]
    o = Olcum(noktalar)
    if len(noktalar) < 4:
        o.hata = "Eğri oturtmak için yeterli ölçüm alınamadı."
        return o
    adaylar = list(ADAYLAR)
    if tahmin and not tahmin.ustel_mi and tahmin not in adaylar:
        adaylar.append(tahmin)   # ör. n^1.58
    if ustel_mi:
        son = noktalar[len(noktalar) // 2:]
        (n1, t1), (n2, t2) = son[0], son[-1]
        taban = (t2 / t1) ** (1 / (n2 - n1)) if n2 > n1 else 1
        adaylar += [FAKT] + ([ustel(round(taban, 2))] if taban > 1.15 else [])
    for m in adaylar:
        try:
            hata, a, b = oturt(noktalar, m)
        except OverflowError:
            continue
        if a > 0 or m == SABIT:
            o.uyumlar.append((m, hata, a, b))
    o.uyumlar.sort(key=lambda u: u[1])
    en_az = o.uyumlar[0][1]
    esik = max(0.05, min(en_az * 1.5, en_az + 0.05))
    o.uygunlar = sorted(u[0] for u in o.uyumlar if u[1] <= esik)
    o.secilen = o.uygunlar[0]   # veriyi aynı derecede açıklayanlar arasında en yavaş büyüyeni
    return o


def olc(kod, ad, girdi, tahmin, sure=3.0):
    noktalar, hata = calistir(kod, ad, girdi, tahmin.ustel_mi, sure)
    if len(noktalar) < 4:
        return Olcum(noktalar, hata=hata or "Süre dolduğu için yeterli ölçüm alınamadı.")
    return sec(noktalar, tahmin.ustel_mi, tahmin)


def karsilastir(tahmin, o):
    """(durum, açıklama) — durum: uyumlu / hizli / yavas / belirsiz / yok"""
    if o.secilen is None:
        return "yok", o.hata
    s = o.secilen
    if tahmin not in o.uygunlar and o.uyumlar[0][1] > 0.25:
        return "belirsiz", "Süreler düzensiz arttı, hiçbir sınıfa iyi oturmuyor. Bu ölçümle karar verilemez."
    if s == SABIT and tahmin != SABIT:
        return "belirsiz", ("Süre bu girdilerde neredeyse hiç artmadı, ölçüm karar vermeye yetmiyor. "
                            "Girdi en kötü durumu tetiklemiyor olabilir.")
    if tahmin in o.uygunlar or s == tahmin or s.taban > 1 and tahmin.taban > 1 and abs(s.taban - tahmin.taban) < .15:
        return "uyumlu", "Ölçülen süreler tahminle uyumlu."
    if (s.fakt, s.taban, s.us) == (tahmin.fakt, tahmin.taban, tahmin.us):
        return "uyumlu", "Ölçüm tahminle uyumlu; yalnızca log çarpanı farklı, onu süre ölçerek güvenle ayırmak mümkün değil."
    if s < tahmin:
        return "hizli", ("Bu girdilerde tahminden daha yavaş büyüyor. Tahmin en kötü durum içindir; "
                         "girdin en kötü durumu tetiklemiyor ya da tahmin gereğinden büyük olabilir.")
    return "yavas", ("Süre tahminden hızlı büyüyor. Gözden kaçan bir maliyet olabilir "
                     "(ör. çok büyük sayılarla işlem) ya da tahmin hatalıdır.")
