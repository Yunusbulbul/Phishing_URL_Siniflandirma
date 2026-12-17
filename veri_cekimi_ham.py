import time
import requests
import pandas as pd
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

HEDEF_SAYI = 1500
CIKTI_DOSYASI = "url_orijinal_veri_phishstats.xlsx"
PHISHSTATS_API_KEY = ""  # Varsa 'psk_...' anahtarını buraya yazabilirsin

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}


def zararli_url_cek(hedef=HEDEF_SAYI):
    kayitlar = []
    istek_basliklari = dict(HEADERS)
    if PHISHSTATS_API_KEY.strip():
        istek_basliklari["X-API-Key"] = PHISHSTATS_API_KEY.strip()

    # PhishStats güncel API uç noktası (sayfalamalı JSON)
    sayfa = 0
    while len(kayitlar) < hedef and sayfa < 25:
        try:
            api_url = f"https://api.phishstats.info/api/phishing?_sort=-id&_size=100&_p={sayfa}"
            r = requests.get(api_url, headers=istek_basliklari, timeout=20)
            if r.status_code != 200:
                print(f"PhishStats API durum kodu ({r.status_code}) sayfa {sayfa}: {r.text[:200]}")
                break

            veriler = r.json()
            if not isinstance(veriler, list) or not veriler:
                break

            for item in veriler:
                url = item.get("url", "")
                if url:
                    kayitlar.append({
                        "url": str(url),
                        "kaynak": "PhishStats_API",
                        "sinif": "Zararli"
                    })
                    if len(kayitlar) >= hedef:
                        break

            print(f"PhishStats API (Sayfa {sayfa}) sonrası toplam ham Zararli kayıt: {len(kayitlar)}")
            sayfa += 1
            time.sleep(1.5)
        except Exception as e:
            print(f"PhishStats API hatası (Sayfa {sayfa}): {e}")
            break

    return kayitlar


def zararsiz_url_cek(hedef=HEDEF_SAYI):
    baslangic_sayfalari = [
        "https://tr.wikipedia.org/wiki/Anasayfa",
        "https://en.wikipedia.org/wiki/Main_Page",
        "https://www.bbc.com/news",
        "https://www.trthaber.com/",
        "https://docs.python.org/3/",
        "https://www.w3schools.com/",
        "https://www.sciencedaily.com/",
        "https://www.nasa.gov/",
        "https://github.com/explore",
        "https://www.selcuk.edu.tr/"
    ]

    ziyaret_edilen = set()
    kuyruk = list(baslangic_sayfalari)
    kayitlar = []

    while kuyruk and len(kayitlar) < hedef:
        mevcut_url = kuyruk.pop(0)
        if mevcut_url in ziyaret_edilen:
            continue
        ziyaret_edilen.add(mevcut_url)

        try:
            r = requests.get(mevcut_url, headers=HEADERS, timeout=10)
            if r.status_code != 200:
                continue

            soup = BeautifulSoup(r.text, "html.parser")
            kaynak_domain = urlparse(mevcut_url).netloc

            for a_tag in soup.find_all("a", href=True):
                ham_href = a_tag["href"]
                tam_url = urljoin(mevcut_url, ham_href)

                kayitlar.append({
                    "url": str(tam_url),
                    "kaynak": f"Scraping_{kaynak_domain}",
                    "sinif": "Zararsiz"
                })

                if len(kuyruk) < 300 and tam_url.startswith("http") and tam_url not in ziyaret_edilen:
                    kuyruk.append(tam_url)

                if len(kayitlar) >= hedef:
                    break

            time.sleep(0.5)
        except Exception:
            continue

    return kayitlar


def main():
    zararli_df = pd.DataFrame(zararli_url_cek(HEDEF_SAYI))
    zararsiz_df = pd.DataFrame(zararsiz_url_cek(HEDEF_SAYI))

    ham_df = pd.concat([zararli_df, zararsiz_df], ignore_index=True)
    ham_df.to_excel(CIKTI_DOSYASI, index=False)

    print("\n--- HAM VERİ BİRLEŞTİRME TAMAMLANDI ---")
    print(f"Kaydedilen dosya : {CIKTI_DOSYASI}")
    print(f"Toplam ham kayıt : {len(ham_df)}")
    if "sinif" in ham_df.columns:
        print(ham_df["sinif"].value_counts())


if __name__ == "__main__":
    main()