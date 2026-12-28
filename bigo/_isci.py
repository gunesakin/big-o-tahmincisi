"""olcum.py tarafından ayrı süreçte çalıştırılır; her ölçümü bir JSON satırı olarak yazar."""
import copy
import gc
import json
import random
import sys
import threading
import time

R = random.Random(7)


def rastgele(n):
    """Birbirinden farklı n sayı, karışık sırada."""
    return R.sample(range(1, 4 * n + 2), n)


def sirali(n):
    return list(range(n))


def ters(n):
    return list(range(n, 0, -1))


def asal(n):
    """n'den küçük olmayan ilk asal sayı."""
    while n < 2 or any(n % i == 0 for i in range(2, int(n ** .5) + 1)):
        n += 1
    return n


def fibonacci(n):
    """n'yi geçmeyen ardışık iki Fibonacci sayısı (Öklid'in en kötü durumu)."""
    a, b = 1, 1
    while a + b <= n:
        a, b = b, a + b
    return b, a


def metin(n):
    return "".join(R.choice("abcd") for _ in range(n))


def matris(n):
    return [[R.randrange(10) for _ in range(n)] for _ in range(n)]


def graf(n):
    """Her düğümden 3 rastgele kenar çıkan graf (komşuluk listesi)."""
    return {i: [(i + 1) % n] + [R.randrange(n) for _ in range(2)] for i in range(n)}


def toplu_olc(f, a, tek):
    """Zamanlayıcının göremeyeceği kadar kısa süreler için çok sayıda çağrının ortalaması.
    Fonksiyon girdisini değiştiriyorsa uygulanmaz: ikinci çağrı aynı işi yapmaz."""
    a = a if isinstance(a, tuple) else (a,)
    once = copy.deepcopy(a)
    f(*a)
    if a != once:
        return tek
    kac = max(5, int(300e-6 / max(tek, 1e-7)))
    en_iyi = float("inf")
    for _ in range(5):
        t = time.perf_counter()
        for _ in range(kac):
            f(*a)
        en_iyi = min(en_iyi, (time.perf_counter() - t) / kac)
    return en_iyi


def ana():
    istek = json.loads(sys.stdin.buffer.read())
    cikis = sys.stdout
    sys.stdout = open("/dev/null" if sys.platform != "win32" else "NUL", "w")   # kullanıcının print'leri

    def yaz(**v):
        cikis.write(json.dumps(v) + "\n")
        cikis.flush()
    try:
        ortam = {"__name__": "olculen"}
        exec(compile(istek["kod"], "<kod>", "exec"), ortam)
        f = ortam[istek["ad"]]
        varsayilan = copy.deepcopy(getattr(f, "__defaults__", None))
        uretec = compile(istek["girdi"], "<girdi>", "eval")
        yardimci = dict(rastgele=rastgele, sirali=sirali, ters=ters, metin=metin, matris=matris, graf=graf,
                        asal=asal, fibonacci=fibonacci, random=R)
        basla = time.perf_counter()
        gc.disable()
        n = 1 if istek["ustel"] else 8
        while n <= (60 if istek["ustel"] else 2 ** 16):
            en_iyi, toplam, tur = float("inf"), 0.0, 0
            # Gürültüye karşı en kısa süre alınır; her tur taze girdi kullanır (yerinde değişenler için).
            while tur < 3 or toplam < 0.002 and tur < 200:
                tur_basi = time.perf_counter()
                a = eval(uretec, dict(yardimci, n=n))
                a = a if isinstance(a, tuple) else (a,)
                if hasattr(f, "cache_clear"):
                    f.cache_clear()
                if varsayilan:
                    f.__defaults__ = copy.deepcopy(varsayilan)
                t = time.perf_counter()
                f(*a)
                t = time.perf_counter() - t
                en_iyi, toplam, tur = min(en_iyi, t), toplam + t, tur + 1
                if time.perf_counter() - tur_basi > 0.15:
                    break
            if en_iyi < 50e-6 and not hasattr(f, "cache_clear") and not varsayilan:
                en_iyi = toplu_olc(f, eval(uretec, dict(yardimci, n=n)), en_iyi)
            yaz(n=n, t=max(en_iyi, 1e-9))
            gc.collect()
            if en_iyi > 0.25 or time.perf_counter() - basla > istek["sure"]:
                break
            n = n + 1 if istek["ustel"] else max(n + 1, round(n * 1.5))
    except RecursionError:
        yaz(hata="Özyineleme derinliği sınırı aşıldı.")
    except BaseException as e:
        yaz(hata=f"{type(e).__name__}: {e}")


sys.setrecursionlimit(30_000)
threading.stack_size(128 * 1024 * 1024)
t = threading.Thread(target=ana)
t.start()
t.join()
