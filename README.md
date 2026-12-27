# Big-O Tahmincisi

Python fonksiyonunun zaman karmaşıklığını, kodu çalıştırmadan soyut sözdizim ağacını (AST) gezerek tahmin eden araç.
Python 3.10 veya üstü yeterli, ek paket gerekmez. Geliştirme sürüyor.

```python
from bigo.statik import analiz_et

kod = '''
def f(a):
    for x in a:
        for y in a:
            print(x, y)
'''
print(analiz_et(kod)["f"].maliyet)  # O(n²)
```

Testler: `python -m unittest`
