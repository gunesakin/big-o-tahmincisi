# Big-O Tahmincisi

Python fonksiyonunun zaman karmaşıklığını iki bağımsız yolla bulan araç:

1. **Okuyarak:** Kodu çalıştırmadan soyut sözdizim ağacını (AST) gezer ve en kötü durumu tahmin eder.
2. **Ölçerek:** Fonksiyonu büyüyen girdilerle çalıştırır, sürelere eğri oturtur ve tahmini kontrol eder.

![Fibonacci için tahmin ve ölçüm](gorseller/arayuz.jpg)

## Çalıştırma

Python 3.10 veya üstü yeterli, ek paket gerekmez. Mac ve Linux'ta gerekirse `python3` yazın.

```
python sunucu.py                          # http://localhost:8001
python -m bigo dosya.py                   # komut satırından tahmin
python -m bigo dosya.py fonksiyon --olc   # tahmin ve ölçüm
python degerlendir.py --olc               # tüm örneklerle sınama
python -m unittest                        # testler
```

Ölçüm, verilen kodu bu bilgisayarda çalıştırır. Güvenmediğiniz kodu ölçmeyin.

## Doğruluk

| Örnek kümesi | Doğru tahmin |
|---|---|
| Geliştirirken kullanılan örnekler | 32 / 35 |
| Geliştirme sırasında bakılmayan örnekler (ilk deneme) | 14 / 16 |

İki küme de küçük ve ders kitabı tarzı fonksiyonlardan oluşuyor; büyük, gerçek projelerdeki başarıyı göstermez.

## Nasıl çalışıyor?

- **Döngüler:** Her değişken için "n cinsinden ne kadar büyük olabilir" bilgisi taşınır. Döngünün tur sayısı bundan
  çıkarılır ve gövdeyle çarpılır. Sayaç her turda ikiye bölünüyorsa log n, `i * i <= n` ise √n bulunur.
- **İtfa (amortize) analizi:** İki gösterge ve kayan pencerede iç döngünün sayacı başa sarılmaz, bu yüzden O(n²) değil O(n) çıkar.
- **Gizli maliyetler:** Dilimleme, `x in liste`, `pop(0)`, `sorted` gibi tek satırlık ama pahalı işlemler sayılır.
- **Özyineleme:** Bağıntı kurulur. `T(n) = aT(n/b) + f(n)` Master teoremiyle, `T(n) = aT(n-1) + f(n)` ayrıca çözülür.
  Önbellek varsa farklı durum sayısı kullanılır.
- **Ölçüm:** Süreler 1, log n, √n, n, n log n, n², n³ gibi sınıflara göreli en küçük karelerle oturtulur.

## Neleri yapamıyor?

Bir programın karmaşıklığını her durumda doğru bulan bir algoritma yoktur (durma problemi), bu yüzden araç sezgisel çalışır.
Bilinen yanlışları testlerde de kayıtlı:

| Örnek | Doğrusu | Araç | Neden |
|---|---|---|---|
| Her turda yarıya inen iç döngü | O(n) | O(n log n) | n + n/2 + n/4 + ... toplamını tanımıyor |
| Aşağıdan yukarı birleştirme | O(n log n) | O(n² log² n) | Adımı büyüyen `range`i tanımıyor |
| Karşılıklı özyineleme | O(n) | O(1), uyarıyla | Desteklenmiyor |
| N vezir | O(n!) | O(n² · n!) | Yapraklardaki işi fazla sayıyor |
| Pascal üçgeni | O(n²) | O(n) | Her turda uzayan satırı fark etmiyor |

- Tüm parametreler aynı `n` büyüklüğünde kabul edilir, O(V + E) gibi iki değişkenli sonuçlar verilmez.
- Süre ölçerek n ile n log n güvenle ayırt edilemez, araç bunu "uyumlu" sayar.
- Çok büyük sayılarla işlem statik tahminde sabit sayılır. Faktöriyelde ölçümün O(n²) çıkması bundandır.

## Yapı

- `bigo/maliyet.py`: karmaşıklık sınıfları ve cebri
- `bigo/statik.py`: AST ile tahmin
- `bigo/olcum.py`, `bigo/_isci.py`: ayrı süreçte ölçüm ve eğri oturtma
- `bigo/ornekler.py`, `bigo/gorulmemis.py`: cevabı bilinen örnekler
- `sunucu.py`, `index.html`: web arayüzü
