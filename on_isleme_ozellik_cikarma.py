import ipaddress
import math
import re
from urllib.parse import urlparse
import pandas as pd

HAM_DOSYA = "url_orijinal_veri_son.xlsx"
ISLENMIS_DOSYA = "url_islenmis_veri.xlsx"

SUPHELI_KELIMELER = [
    "login", "signin", "verify", "account", "update", "secure", "banking",
    "confirm", "password", "credential", "wallet", "free", "bonus", "gift",
    "urgent", "suspend", "invoice", "support", "webscr", "ebayisapi", "cmd"
]

UCRETSIZ_BARINDIRMA_VEYA_RISKLI = {
    "000webhostapp.com", "wixsite.com", "weebly.com", "blogspot.com",
    "wordpress.com", "github.io", "gitlab.io", "herokuapp.com",
    "netlify.app", "vercel.app", "pages.dev", "duckdns.org",
    "tk", "ml", "ga", "cf", "gq", "xyz", "top", "club", "online", "site", "icu", "buzz"
}

YAYGIN_TLD_LISTESI = {
    "com", "org", "net", "edu", "gov", "mil", "int",
    "tr", "uk", "de", "fr", "jp", "cn", "ru", "br", "ca", "au", "in", "it", "es", "nl",
    "io", "co", "ai", "app", "dev", "me", "info", "biz"
}


def shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    freq = {}
    for ch in text:
        freq[ch] = freq.get(ch, 0) + 1
    n = len(text)
    return -sum((c / n) * math.log2(c / n) for c in freq.values())


def hostname_ve_tld_ayir(hostname: str):
    host = (hostname or "").strip(".").lower()
    if not host:
        return "", "", 0

    try:
        ipaddress.ip_address(host)
        # Hostname doğrudan IP adresi ise TLD yoktur
        return host, "", 0
    except ValueError:
        pass

    parcalar = [p for p in host.split(".") if p]
    if len(parcalar) >= 2:
        tld = parcalar[-1]
        # İki parçalı yaygın ülke+kurum TLD durumları (örn. com.tr, co.uk, gov.tr)
        if len(parcalar) >= 3 and len(parcalar[-2]) <= 3 and parcalar[-2] in {"com", "net", "org", "gov", "edu", "mil", "co", "ac"}:
            tld = f"{parcalar[-2]}.{parcalar[-1]}"
            alt_alan_sayisi = max(len(parcalar) - 3, 0)
        else:
            alt_alan_sayisi = max(len(parcalar) - 2, 0)
        return host, tld, alt_alan_sayisi

    return host, "", 0


def ip_adresi_mi(host: str) -> int:
    if not host:
        return 0
    try:
        ipaddress.ip_address(host)
        return 1
    except ValueError:
        return 0


def ucretsiz_barindirma_veya_riskli_mi(host: str, tld: str) -> int:
    if not host:
        return 0
    if host in UCRETSIZ_BARINDIRMA_VEYA_RISKLI:
        return 1
    if any(host.endswith("." + d) for d in UCRETSIZ_BARINDIRMA_VEYA_RISKLI if "." in d):
        return 1
    son_tld = tld.split(".")[-1] if tld else ""
    if son_tld in UCRETSIZ_BARINDIRMA_VEYA_RISKLI or tld in UCRETSIZ_BARINDIRMA_VEYA_RISKLI:
        return 1
    return 0


def yaygin_tld_mi(tld: str) -> int:
    if not tld:
        return 0
    if tld in YAYGIN_TLD_LISTESI:
        return 1
    son_tld = tld.split(".")[-1]
    return 1 if son_tld in YAYGIN_TLD_LISTESI else 0


def url_ozelliklerini_cikar(url: str) -> dict:
    url_str = str(url)
    parsed = urlparse(url_str)

    netloc = parsed.netloc or ""
    host, tld, alt_alan_sayisi = hostname_ve_tld_ayir(parsed.hostname or "")
    path = parsed.path or ""
    query = parsed.query or ""

    url_len = len(url_str)
    rakam_sayisi = sum(ch.isdigit() for ch in url_str)
    harf_sayisi = sum(ch.isalpha() for ch in url_str)
    ozel_karakter_sayisi = sum(not ch.isalnum() for ch in url_str)
    rakam_orani = round(rakam_sayisi / url_len, 6) if url_len > 0 else 0.0

    url_kucuk = url_str.lower()
    supheli_kelime_sayisi = sum(
        len(re.findall(r"\b" + re.escape(kelime) + r"\b", url_kucuk))
        if kelime.isalpha()
        else url_kucuk.count(kelime)
        for kelime in SUPHELI_KELIMELER
    )

    ip_var = ip_adresi_mi(host)
    ucretsiz_risk = ucretsiz_barindirma_veya_riskli_mi(host, tld)
    yaygin = yaygin_tld_mi(tld)

    return {
        "url_uzunlugu": int(url_len),
        "domain_uzunlugu": int(len(netloc)),
        "yol_uzunlugu": int(len(path)),
        "sorgu_uzunlugu": int(len(query)),
            "https_mi": int(1 if parsed.scheme.lower() == "https" else 0),
        "nokta_sayisi": int(url_str.count(".")),
        "alt_alan_sayisi": int(alt_alan_sayisi),
        "tire_sayisi": int(url_str.count("-")),
        "alt_cizgi_sayisi": int(url_str.count("_")),
        "egik_cizgi_sayisi": int(url_str.count("/")),
        "ozel_karakter_sayisi": int(ozel_karakter_sayisi),
        "rakam_sayisi": int(rakam_sayisi),
        "harf_sayisi": int(harf_sayisi),
        "rakam_orani": float(rakam_orani),
        "parametre_sayisi": int(query.count("=")),
        "shannon_entropi": float(round(shannon_entropy(url_str), 6)),
        "ip_adresi_var": int(ip_var),
        "supheli_kelime_sayisi": int(supheli_kelime_sayisi),
        "ucretsiz_barindirma": int(ucretsiz_risk),
        "tld_uzunlugu": int(len(tld)),
        "yaygin_tld": int(yaygin),
    }


def on_isleme_ve_ozellik_cikar(ham_yol: str = HAM_DOSYA, cikti_yol: str = ISLENMIS_DOSYA):
    # Ham dosyayı yalnızca okuyoruz; üzerine hiçbir şekilde yazılmıyor
    df_ham = pd.read_excel(ham_yol)
    ham_satir = len(df_ham)

    # 1. Eksik veya boş URL'leri temizle
    df = df_ham.dropna(subset=["url"]).copy()
    df["url"] = df["url"].astype(str).str.strip()
    df = df[df["url"] != ""]

    # 2. Geçerli http/https protokolü ve hostname doğrulaması
    df = df[
        df["url"].apply(
            lambda u: urlparse(u).scheme.lower() in ("http", "https") and bool(urlparse(u).hostname)
        )
    ].copy()

    # 3. Tekrarlayan (duplicate) URL kayıtlarını kaldır
    df = df.drop_duplicates(subset=["url"], keep="first").copy()

    # 4. Hedef sınıfı (sinif: 1 Zararlı, 0 Zararsız) standartlaştır
    sinif_esleme = {
        "Zararli": 1, "zararli": 1, "Zararlı": 1, "zararlı": 1,
        "Malicious": 1, "malicious": 1, "Phishing": 1, "phishing": 1,
        1: 1, "1": 1,
        "Zararsiz": 0, "zararsiz": 0, "Zararsız": 0, "zararsız": 0,
        "Benign": 0, "benign": 0, "Legitimate": 0, "legitimate": 0,
        0: 0, "0": 0,
    }
    df["sinif_temiz"] = df["sinif"].map(sinif_esleme)
    df = df.dropna(subset=["sinif_temiz"]).copy()
    df["sinif_temiz"] = df["sinif_temiz"].astype(int)

    # 5. Satır sırasını sabit tohum ile karıştır
    df = df.sample(frac=1.0, random_state=42).reset_index(drop=True)

    # 6. 21 özniteliği çıkar
    ozellik_df = pd.DataFrame([url_ozelliklerini_cikar(u) for u in df["url"]])

    # Model ve inceleme tablosu: 21 öznitelik + ikili sinif sütunu (1/0)
    model_df = ozellik_df.copy()
    model_df["sinif"] = df["sinif_temiz"].values

    # İsteğe bağlı referans sütunları (url ve kaynak) en başa veya ayrı takip için
    son_df = pd.concat(
        [
            df[["url", "kaynak"]].reset_index(drop=True),
            model_df.reset_index(drop=True),
        ],
        axis=1,
    )

    son_df.to_excel(cikti_yol, index=False)

    print(f"Ham kayıt sayısı          : {ham_satir}")
    print(f"Temizlik sonrası kayıt    : {len(son_df)}")
    print(f"Öznitelik sayısı          : {ozellik_df.shape[1]}")
    print(f"Kaydedilen dosya          : {cikti_yol}")
    print("Sınıf dağılımı (1=Zararlı, 0=Zararsız):")
    print(son_df["sinif"].value_counts())


if __name__ == "__main__":
    on_isleme_ve_ozellik_cikar()