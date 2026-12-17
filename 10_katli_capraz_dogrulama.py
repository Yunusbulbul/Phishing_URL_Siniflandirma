import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick

from sklearn.model_selection import StratifiedKFold, cross_validate, cross_val_predict
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.neighbors import KNeighborsClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
)

ISLENMIS_DOSYA = "url_islenmis_veri.xlsx"
CIKTI_EXCEL = "10_katli_capraz_dogrulama_sonuclari.xlsx"
CIKTI_GRAFIK = "10_katli_capraz_dogrulama_grafik.png"

OZELLIK_SUTUNLARI = [
    "url_uzunlugu",
    "domain_uzunlugu",
    "yol_uzunlugu",
    "sorgu_uzunlugu",
    "https_mi",
    "nokta_sayisi",
    "alt_alan_sayisi",
    "tire_sayisi",
    "alt_cizgi_sayisi",
    "egik_cizgi_sayisi",
    "ozel_karakter_sayisi",
    "rakam_sayisi",
    "harf_sayisi",
    "rakam_orani",
    "parametre_sayisi",
    "shannon_entropi",
    "ip_adresi_var",
    "supheli_kelime_sayisi",
    "ucretsiz_barindirma",
    "tld_uzunlugu",
    "yaygin_tld",
]


def main():
    df = pd.read_excel(ISLENMIS_DOSYA)

    X = df[OZELLIK_SUTUNLARI]
    y = df["sinif"].astype(int)

    print(f"Kayıt sayısı     : {len(df)}")
    print(f"Öznitelik sayısı : {X.shape[1]}")
    print("Sınıf dağılımı (1=Zararlı, 0=Zararsız):", y.value_counts().to_dict(), "\n")

    cv = StratifiedKFold(n_splits=10, shuffle=True, random_state=42)

    modeller = {
        "Lojistik Regresyon": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(max_iter=1000, random_state=42)),
        ]),
        "k-NN (k=7)": Pipeline([
            ("scaler", StandardScaler()),
            ("clf", KNeighborsClassifier(n_neighbors=7, metric="euclidean")),
        ]),
        "Rastgele Orman": RandomForestClassifier(
            n_estimators=200, random_state=42
        ),
    }

    metrikler = {
        "acc": "accuracy",
        "prec": "precision",
        "rec": "recall",
        "f1": "f1",
    }

    ozet_tablo = []
    kat_tablo = []

    for ad, model in modeller.items():
        cv_sonuc = cross_validate(model, X, y, cv=cv, scoring=metrikler)
        y_tahmin = cross_val_predict(model, X, y, cv=cv)

        for kat_no in range(10):
            kat_tablo.append({
                "Algoritma": ad,
                "Kat": kat_no + 1,
                "Dogruluk (%)": round(cv_sonuc["test_acc"][kat_no] * 100, 2),
                "Kesinlik (%)": round(cv_sonuc["test_prec"][kat_no] * 100, 2),
                "Duyarlilik (%)": round(cv_sonuc["test_rec"][kat_no] * 100, 2),
                "F1-Skor (%)": round(cv_sonuc["test_f1"][kat_no] * 100, 2),
            })

        acc_ort = np.mean(cv_sonuc["test_acc"]) * 100
        acc_std = np.std(cv_sonuc["test_acc"]) * 100
        genel_acc = accuracy_score(y, y_tahmin) * 100
        genel_prec = precision_score(y, y_tahmin) * 100
        genel_rec = recall_score(y, y_tahmin) * 100
        genel_f1 = f1_score(y, y_tahmin) * 100
        cm = confusion_matrix(y, y_tahmin)

        ozet_tablo.append({
            "Algoritma": ad,
            "10-Kat Ort. Dogruluk (%)": round(acc_ort, 2),
            "Std. Sapma (%)": round(acc_std, 2),
            "Genel Dogruluk (%)": round(genel_acc, 2),
            "Kesinlik (%)": round(genel_prec, 2),
            "Duyarlilik (%)": round(genel_rec, 2),
            "F1-Skor (%)": round(genel_f1, 2),
        })

        print(f"=== {ad} ===")
        print(f"10-Kat Ort. Doğruluk : %{acc_ort:.2f} (±%{acc_std:.2f})")
        print(f"Genel Doğruluk       : %{genel_acc:.2f}")
        print(f"Kesinlik (Precision) : %{genel_prec:.2f}")
        print(f"Duyarlılık (Recall)  : %{genel_rec:.2f}")
        print(f"F1-Skor              : %{genel_f1:.2f}")
        print("Karmaşıklık Matrisi [Satır: Gerçek (0,1), Sütun: Tahmin (0,1)]:")
        print(cm, "\n")

    ozet_df = pd.DataFrame(ozet_tablo)
    kat_df = pd.DataFrame(kat_tablo)

    print("--- ÖZET KARŞILAŞTIRMA TABLOSU ---")
    print(ozet_df.to_string(index=False))

    with pd.ExcelWriter(CIKTI_EXCEL, engine="openpyxl") as writer:
        ozet_df.to_excel(writer, sheet_name="Ozet", index=False)
        kat_df.to_excel(writer, sheet_name="Kat_Detay", index=False)

    # --- GÜNCELLENEN GRAFİK ÇİZİM BÖLÜMÜ ---
    grafik_df = ozet_df.set_index("Algoritma")[
        ["10-Kat Ort. Dogruluk (%)", "Kesinlik (%)", "Duyarlilik (%)", "F1-Skor (%)"]
    ].rename(columns={
        "10-Kat Ort. Dogruluk (%)": "Doğruluk (%)",
        "Duyarlilik (%)": "Duyarlılık (%)",
    })

    renkler = ["#1f4e78", "#ed7d31", "#2e854d", "#c0392b"]

    fig, ax = plt.subplots(figsize=(11, 6))
    grafik_df.plot(
        kind="bar",
        ax=ax,
        color=renkler,
        width=0.72,
        edgecolor="#333333",
        linewidth=0.7,
    )

    ax.set_title(
        "10-Katlı Çapraz Doğrulama Algoritma Performans Karşılaştırması",
        fontsize=13,
        fontweight="bold",
        pad=38,
    )
    ax.set_ylabel("Başarım Oranı (%)", fontsize=11, fontweight="bold")
    ax.set_xlabel("")
    ax.set_ylim(94, 100.8)
    ax.set_yticks(range(94, 101))
    ax.yaxis.set_major_formatter(mtick.FormatStrFormatter("%%%d"))
    ax.set_xticklabels(grafik_df.index, rotation=0, fontsize=11, fontweight="bold")

    ax.grid(axis="y", linestyle="--", alpha=0.45, zorder=0)
    ax.set_axisbelow(True)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    ax.legend(
        loc="upper center",
        bbox_to_anchor=(0.5, 1.11),
        ncol=4,
        frameon=True,
        fontsize=9.5,
    )

    for container in ax.containers:
        ax.bar_label(
            container,
            fmt="%.2f",
            padding=4,
            fontsize=9.5,
            fontweight="bold",
            color="#111111",
        )

    plt.tight_layout()
    plt.savefig(CIKTI_GRAFIK, dpi=300)

    print(f"\nSonuç Excel dosyası : {CIKTI_EXCEL}")
    print(f"Grafik dosyası      : {CIKTI_GRAFIK}")


if __name__ == "__main__":
    main()