# Oltalama (Phishing) ve Zararsız URL Sınıflandırması

Canlı API ve web kazıma yöntemleriyle toplanan URL verileri üzerinden, yalnızca adres yapısından çıkarılan 21 sözcüksel ve yapısal öznitelik kullanılarak oltalama (phishing) tespiti yapan Python projesi.

## Proje Akışı ve Dosyalar

1. **`veri_cekimi_ham.py`** — Zararlı URL'leri **PhishStats API** üzerinden (1.000 adet), zararsız URL'leri ise **BeautifulSoup** ile İngilizce Wikipedia, Türkçe Wikipedia ve BBC News sitelerinden (1.500 adet) canlı olarak toplar ve `url_orijinal_veri.xlsx` dosyasına kaydeder.
2. **`on_isleme_ozellik_cikarma.py`** — Geçersiz/boş ve tekrar eden URL'leri temizleyerek **1.956 benzersiz kayıt** (994 Zararlı, 962 Zararsız) oluşturur, 21 sayısal özniteliği çıkarır ve hedef sınıfı sayısallaştırır (`1`: Zararlı, `0`: Zararsız). Çıktı: `url_islenmis_veri.xlsx`.
3. **`10_katli_capraz_dogrulama.py`** — 21 öznitelik üzerinde (`url` ve `kaynak` sütunları modele verilmeden) **10-katlı tabakalı çapraz doğrulama** uygular, sonuçları `10_katli_capraz_dogrulama_sonuclari.xlsx` ve `10_katli_capraz_dogrulama_grafik.png` dosyalarına kaydeder.

## 10-Katlı Çapraz Doğrulama Sonuçları

| Algoritma                          | Doğruluk (%) | Kesinlik (%) | Duyarlılık (%) | F1-Skor (%) |
| :---                               | :---:        | :---:        | :---:          | :---: |
| **Rastgele Orman (Random Forest)** | **98.88**    | 98.31        | **99.50**      | **98.90** |
| **k-NN (k=7)**                     | 98.16        | **99.08**    | 97.28          | 98.17 |
| **Lojistik Regresyon**             | 97.44        | 98.66        | 96.28          | 97.45 |

## Kurulum ve Çalıştırma

```bash
pip install requests beautifulsoup4 pandas openpyxl numpy scikit-learn matplotlib
python veri_cekimi_ham.py
python on_isleme_ozellik_cikarma.py
python 10_katli_capraz_dogrulama.py
```

## Güvenlik Uyarısı

> `url_orijinal_veri.xlsx` ve `url_islenmis_veri.xlsx` dosyalarındaki zararlı URL'ler yalnızca eğitim ve araştırma amaçlıdır. Bu bağlantılara tarayıcıdan tıklamayınız.

## Geliştiriciler

- Yunus Bülbül
- Yiğit Sürmeli
