import unittest

from bigo.gorulmemis import GORULMEMIS
from bigo.ornekler import ORNEKLER
from bigo.statik import analiz_et

# Aracın bilinen sınırları; README'de açıklanıyor. Biri düzelirse test bunu da haber verir.
BILINEN_YANLIS = {"Azalan iş (geometrik toplam)", "Aşağıdan yukarı birleştirme", "Karşılıklı özyineleme",
                  "N vezir", "Pascal üçgeni"}


def tahmin(kod):
    return str(list(analiz_et(kod).values())[-1].maliyet)


class StatikTesti(unittest.TestCase):
    def test_ornekler(self):
        for ad, beklenen, kod in ORNEKLER + GORULMEMIS:
            with self.subTest(ad):
                self.assertEqual(tahmin(kod) == str(beklenen), ad not in BILINEN_YANLIS)

    def test_art_arda_donguler_carpilmaz(self):
        self.assertEqual(tahmin("def f(a):\n for x in a: pass\n for x in a: pass"), "O(n)")

    def test_sabit_dongu(self):
        self.assertEqual(tahmin("def f(a):\n for i in range(100):\n  a[0] += i"), "O(1)")

    def test_anlasilmayan_dongu_uyarir(self):
        r = analiz_et("def f(n):\n while n != 1:\n  n = 3 * n + 1 if n % 2 else n // 2")["f"]
        r2 = analiz_et("def g(n):\n while n != 1:\n  if n % 2:\n   n = 3 * n + 1\n  else:\n   n = n // 2")["g"]
        self.assertEqual((r.guven, r2.guven), ("düşük", "düşük"))

    def test_kod_calistirilmaz(self):
        analiz_et("raise SystemExit('çalıştı')\ndef f(n): return n")


if __name__ == "__main__":
    unittest.main()
