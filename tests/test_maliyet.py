import unittest

from bigo.maliyet import KOK, LOG, N, NLOGN, SABIT, Maliyet, ustel


class MaliyetTesti(unittest.TestCase):
    def test_siralama(self):
        sirali = [SABIT, LOG, KOK, N, NLOGN, N.kuvvet(2), ustel(1.5), ustel(2), Maliyet(fakt=1)]
        self.assertEqual(sorted(reversed(sirali)), sirali)

    def test_yazim(self):
        self.assertEqual(str(SABIT), "O(1)")
        self.assertEqual(str(NLOGN), "O(n log n)")
        self.assertEqual(str(N.kuvvet(2) * ustel(2)), "O(n² · 2^n)")

    def test_yerine(self):
        self.assertEqual(N.kuvvet(2).yerine(KOK), N)
        self.assertEqual(N.yerine(SABIT), SABIT)


if __name__ == "__main__":
    unittest.main()
