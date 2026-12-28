import random
import unittest

from bigo.maliyet import KOK, LOG, N, SABIT, ustel
from bigo.olcum import karsilastir, olc, sec


class EgriTesti(unittest.TestCase):
    """Cevabı bilinen yapay süreler: gerçek zamanlamaya bağlı değil."""

    def test_siniflar(self):
        r = random.Random(1)
        for m in (LOG, KOK, N, N.kuvvet(2), N.kuvvet(3)):
            nokta = [(n, (1e-6 * m.deger(n) + 1e-6) * r.uniform(.99, 1.01)) for n in (2 ** k for k in range(3, 15))]
            with self.subTest(str(m)):
                self.assertIn(m, sec(nokta).uygunlar)

    def test_sabit(self):
        self.assertEqual(sec([(2 ** k, 1e-6) for k in range(3, 15)]).secilen, SABIT)

    def test_ustel_taban(self):
        o = sec([(n, 1e-7 * 1.618 ** n) for n in range(1, 30)], ustel_mi=True)
        self.assertAlmostEqual(o.secilen.taban, 1.62, places=2)
        self.assertEqual(karsilastir(ustel(2), o)[0], "hizli")


class CalistirmaTesti(unittest.TestCase):
    def test_hata_mesaji(self):
        self.assertIn("ZeroDivisionError", olc("def f(n): return n / 0", "f", "(n,)", SABIT, 1).hata)

    def test_sonsuz_dongu_durdurulur(self):
        self.assertIsNone(olc("def f(n):\n while True: pass", "f", "(n,)", N, 0.2).secilen)

    def test_print_olcumu_bozmaz(self):
        self.assertGreater(len(olc("def f(n): print(n)", "f", "(n,)", SABIT, 1).noktalar), 4)


if __name__ == "__main__":
    unittest.main()
