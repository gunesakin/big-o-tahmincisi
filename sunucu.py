"""Web arayüzü:  python sunucu.py -> http://localhost:8001

Sunucu, sayfaya yazılan kodu bu bilgisayarda çalıştırır. Bu yüzden yalnızca 127.0.0.1'i dinler
ve istekleri, sayfaya gömülen rastgele anahtarla doğrular: tarayıcıda açık başka bir site
bu sunucuya gizlice kod çalıştıramaz.
"""
import json
import secrets
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from bigo.olcum import karsilastir, olc
from bigo.ornekler import GIRDILER, ORNEKLER
from bigo.statik import analiz_et

PORT = 8001
ANAHTAR = secrets.token_urlsafe(24)
HOSTLAR = {f"localhost:{PORT}", f"127.0.0.1:{PORT}"}
KILIT = threading.Lock()   # aynı anda tek ölçüm; yoksa süreler birbirini bozar


def analiz(istek):
    raporlar = analiz_et(istek["kod"])
    if not raporlar:
        return {"hata": "Kodda fonksiyon bulunamadı. Kodunu bir def içine yaz."}
    ad = istek.get("fonksiyon")
    r = raporlar.get(ad) or list(raporlar.values())[-1]
    return {"fonksiyonlar": {a: str(x.maliyet) for a, x in raporlar.items()}, "ad": r.ad, "tahmin": str(r.maliyet),
            "guven": r.guven, "baginti": r.baginti, "notlar": r.notlar, "uyarilar": r.uyarilar, "girdi": r.girdi}


def olcum(istek):
    r = analiz_et(istek["kod"])[istek["fonksiyon"]]
    with KILIT:
        o = olc(istek["kod"], r.ad, istek["girdi"], r.maliyet)
    durum, aciklama = karsilastir(r.maliyet, o)
    egri = next(([(n, a * r.maliyet.deger(n) + b) for n, _ in o.noktalar]
                 for m, _, a, b in o.uyumlar if m == r.maliyet), None)
    return {"noktalar": o.noktalar, "olculen": str(o.secilen) if o.secilen else None, "durum": durum,
            "aciklama": aciklama, "egri": egri, "tahmin": str(r.maliyet), "ustel": r.maliyet.ustel_mi,
            "uygunlar": [str(m) for m in o.uygunlar]}


class Istek(BaseHTTPRequestHandler):
    def yanitla(self, kod, govde, tur="application/json"):
        veri = govde.encode()
        self.send_response(kod)
        self.send_header("Content-Type", tur + "; charset=utf-8")
        self.send_header("Content-Length", str(len(veri)))
        self.end_headers()
        self.wfile.write(veri)

    def do_GET(self):
        if self.headers.get("Host") not in HOSTLAR:
            return self.yanitla(403, "{}")
        if self.path != "/":
            return self.yanitla(404, "{}")
        with open(Path(__file__).with_name("index.html"), encoding="utf-8") as f:
            sayfa = f.read()
        ornekler = [{"ad": a, "kod": k.strip() + "\n", "girdi": GIRDILER.get(a)} for a, _, k in ORNEKLER]
        self.yanitla(200, sayfa.replace("__ANAHTAR__", ANAHTAR)
                     .replace("__ORNEKLER__", json.dumps(ornekler).replace("<", "\\u003c")), "text/html")

    def do_POST(self):
        if self.headers.get("Host") not in HOSTLAR or \
                not secrets.compare_digest(self.headers.get("X-Anahtar") or "", ANAHTAR):
            return self.yanitla(403, json.dumps({"hata": "Sayfa eski kalmış, yenile."}))
        islem = {"/api/analiz": analiz, "/api/olcum": olcum}.get(self.path)
        if not islem:
            return self.yanitla(404, "{}")
        try:
            istek = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            self.yanitla(200, json.dumps(islem(istek)))
        except SyntaxError as e:
            self.yanitla(400, json.dumps({"hata": f"{e.lineno}. satırda yazım hatası: {e.msg}"}))
        except (KeyError, ValueError):
            self.yanitla(400, json.dumps({"hata": "Geçersiz istek."}))
        except Exception as e:
            self.yanitla(500, json.dumps({"hata": f"Bu kod çözümlenemedi ({type(e).__name__})."}))

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    print(f"http://localhost:{PORT}  (durdurmak için Ctrl+C)")
    ThreadingHTTPServer(("127.0.0.1", PORT), Istek).serve_forever()
