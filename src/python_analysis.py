# 1. kutuphanelerin ice aktarilmasi
# ----- KUTUPHANELER -----
import sqlite3
from pathlib import Path

import pandas as pd

import matplotlib.pyplot as plt #grafik cizmek icin kullandigimiz kutuphane

# ----- KLASOR YOLU -----

# 2. proje klasorunun bulunmasi
project_folder = Path(__file__).resolve().parent.parent

# 3. veritabani yolunun olusturulmasi
database_path = (
    project_folder / "database" / "field_complaints.db"
)

# 4. Cikti ve grafik klasorunun olusturulmasi

output_folder = project_folder / "outputs" # ciktilarin kaydedilecegi klasor yolunu olusturur
output_folder.mkdir(exist_ok = True) #.mkdir klasoru olusturur
# exist_ok = True eger zaten varsa hata verdirmez kullandırmaya devam eder

graphs_folder = output_folder / "graphs" # grafik klasoru yolunu olusturma
graphs_folder.mkdir(exist_ok = True) # grafik klasorunu olusturma

# 5. veritabanı baglantisinin kurulmasi
conn = sqlite3.connect(database_path)

# 6. SQL sorgusunun yazilmasi

complaint_query = """
SELECT
    c.complaint_id,
    c.complaint_date,
    c.resolution_date,
    c.last_update_date,

    vm.model_name,
    vm.vehicle_type,

    cc.category_name,
    
    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score,

    ROUND(
        fm.safety_impact_score * 0.70
        + fm.customer_impact_score * 0.30,
        2
    ) AS combined_impact_score,
    
    c.complaint_description,
    c.severity_level,
    c.status,
    c.complaint_source
    
FROM complaints as c

JOIN vehicle_models as vm
    ON vm.model_id = c.model_id
    
JOIN complaint_categories as cc
    ON cc.category_id = c.category_id
JOIN failure_modes as fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id
    
ORDER BY
    c.complaint_date,
    c.complaint_id;
"""

# 7. SQL sorgusunun pandas'a aktarilmasi
complaints_df = pd.read_sql_query(
    complaint_query,
    conn
)

# 8. Tarih sutununun donusturulmesi ( stringden datetime64 e )

date_columns = [
    "complaint_date",
    "resolution_date",
    "last_update_date",
]

for date_column in date_columns:
    complaints_df[date_column] = pd.to_datetime(
        complaints_df[date_column],
        errors="coerce"
    )

# 9. İlk 5 kaydin gosterilmesi
print("\nİlk 5 kayıt:")
print(complaints_df.head())

# 10. Veri setinin boyutunun gosterilmesi
print("\nVeri seti boyutu:")
print(complaints_df.shape) # .shape DataFrame in satir ve sutun sayisini verir

# istesek ayri ayri da alabiliriz
row_count = complaints_df.shape[0]
column_count = complaints_df.shape[1]

# 11. Sutun veri tiplerinin gosterilmesi
print("\nSütun veri tipleri")
print(complaints_df.dtypes) # .dtypes, her sutunun veri tipini gosterir

# 12. Eksik degerlerin kontrol edilmesi
print("\nEksik deger sayilari:")
print(complaints_df.isna().sum())
# .isna() her hucrenin eksik olup olmadigini kontrol eder
# .sum() true 1 false 0 oldugu icin sum da bu degerleri sayarak(toplayarak) eksik degerleri sayar



# ----- OZET OLUSTURMA VE YAZDIRMA ----- 

# 13. Kategori ozetinin olusturulmasi ve yazdirilmasi
category_summary = (
    complaints_df["category_name"] # category name i sectik
    .value_counts() # sayim yaptik
    .rename_axis("category_name") # index bolumune isim verir
    .reset_index(name = "complaint_count" ) # indexi sutune donusturup ad verir
)
print(category_summary)

# --------------------------------------------------
# FAILURE MODE SUMMARY
# --------------------------------------------------

failure_mode_summary = (
    complaints_df
    .groupby(
        [
            "category_name",
            "failure_mode_name",
            "safety_impact_score",
            "customer_impact_score",
            "combined_impact_score"
        ],
        as_index=False
    )
    .agg(
        complaint_count=(
            "complaint_id",
            "nunique"
        ),

        high_severity_count=(
            "severity_level",
            lambda values: (
                values == "Yüksek"
            ).sum()
        ),

        unresolved_count=(
            "status",
            lambda values: (
                values != "Çözüldü"
            ).sum()
        )
    )
)

# Önce sütun oluşturulur.
failure_mode_summary[
    "impact_priority_score"
] = (
    failure_mode_summary["complaint_count"]
    * failure_mode_summary["combined_impact_score"]
).round(2)

# Daha sonra bu sütuna göre sıralama yapılır.
failure_mode_summary = (
    failure_mode_summary
    .sort_values(
        [
            "impact_priority_score",
            "high_severity_count",
            "complaint_count",
            "failure_mode_name"
        ],
        ascending=[
            False,
            False,
            False,
            True
        ]
    )
    .reset_index(drop=True)
)

print(
    "\nArıza türüne göre şikâyet ve etki özeti:"
)

print(
    failure_mode_summary
)

# 14. Durum ozetinin olusturulmasi ve yazdirilmasi
status_summary = (
    complaints_df["status"]
    .value_counts()
    .rename_axis("status")
    .reset_index(name = "complaint_count" )
)
print(status_summary)

# 15. Onem seviyesine gore sikayet ozeti
severity_order = [
    "Yüksek",
    "Orta",
    "Düşük"
]
severity_summary = (
    complaints_df["severity_level"]
    .value_counts()
    .reindex(
        severity_order,
        fill_value = 0 # 0 olan rowlari da gosterir
    )# sonuclarin sirasini bizim tanimladigimiz listeye gore degistirir
    .rename_axis("severity_level")
    .reset_index(name = "complaint_count")
)
print("\nÖnem seviyesine göre şikayet sayısı:")
print(severity_summary)

# 16. Arac modeline gore ozet olusturma
model_summary = (
    complaints_df["model_name"]
    .value_counts()
    .rename_axis("model_name")
    .reset_index(name = "complaint_count")
)
print("\nAraç modeline göre şikayet sayısı:")
print(model_summary)

# 17. Aylik sikayet ozetini olusturma
monthly_summary = (
    complaints_df
    .assign( # . assign(), DataFrame'e yeni bir sutun eklemek icin kullanilir
        complaint_month =(
            complaints_df["complaint_date"]
            .dt.to_period("M") # tarihleri aya donusturur
            .dt.to_timestamp() # aylik donem bilgisini tekrar tarih tipine donusturur
        )
    )
    .groupby(
        "complaint_month",
        as_index = False # gruplama sutununun indeks yerine normal bir sutun
        # olarak tutulmasini saglar
    )
    .size() # her grup icinde kac satir oldugunu sayar
    .rename(
        columns={
            "size" : "complaint_count"
        }
    )
    .sort_values("complaint_month") # sonuclari siralar
)
print("\nAylara göre şikayet sayısı:")
print(monthly_summary)



# ----- CSV DOSYALARININ YOLUNUN OLUSTURULMASI VE KAYDETME -----

# 18. Ana CSV dosyasinin yolunun olusturulmasi ve ana verinin CSV olarak kaydedilmesi
complaints_output_path = (
    output_folder / "complaints_for_analysis.csv"
)
complaints_df.to_csv(
    complaints_output_path, # dosyanin kaydedilecegi yer
    index = False, # pandas'in otomatik olusturdugu satir numaralarinin CSV ye eklenmesini engeller
    encoding = "utf-8-sig" # yazilis bicimi ( türkce karakterlerin excelde duzgun gorunmesini saglar    
)
# .to_csv(), DataFrame'i CSV dosyasina donusturur.

# 19. Kategori ozetinin yolunun olusturulmasi ve CSV olarak kaydedilmesi
category_output_path = (
    output_folder / "category_summary.csv"
)
category_summary.to_csv(
    category_output_path,
    index = False,
    encoding = "utf-8-sig"
)

# arıza türü özetinin csv olarak kaydedilmesi
failure_mode_summary_output_path = (
    output_folder
    / "failure_mode_summary.csv"
)

failure_mode_summary.to_csv(
    failure_mode_summary_output_path,
    index = False,
    encoding = "utf-8-sig"
)

# 20. Durum ozetinin yolunun olusturulmasi ve CSV olarak kaydedilmesi
status_output_path = (
    output_folder / "status_summary.csv"
)
status_summary.to_csv(
    status_output_path,
    index = False,
    encoding = "utf-8-sig"
)

# 21. Onem seviyesi CSV dosyasinin yolunu olusturma ve kaydetme
severity_output_path = (
    output_folder / "severity_summary.csv"
)
severity_summary.to_csv(
    severity_output_path,
    index = False,
    encoding = "utf-8-sig"
)

# 22. Arac modeli csv yolunun olusturulmasi ve kaydetme
model_output_path = (
    output_folder / "model_summary.csv"
)
model_summary.to_csv(
    model_output_path,
    index = False,
    encoding = "utf-8-sig"
)

# 23. Aylik ozet csv yolunun olusturulmasi ve kaydetme
monthly_output_path = (
    output_folder / "monthly_summary.csv"
)
monthly_summary.to_csv(
    monthly_output_path,
    index = False,
    encoding = "utf-8-sig"
)

# ----- GRAFİKLER -----

# ----- KATEGORİ GRAFİGİ -----
# 24. Kategori grafigi icin yeni cizim alani acma
plt.figure(figsize=(10,6)) # bu satir yeni bir grafik alani olusturur
# figsize = (10,6) grafigin boyutunu belirler (genislik,yukseklik)

# 25. Yatay sutun grafigi olusturma
plt.barh(
    category_summary["category_name"], # Y ekseninde gosterilecek kategori adi
    category_summary["complaint_count"] # Her kategorinin sikayet sayisi
)
plt.title("Kategoriye Göre Şikayet Sayısı") # grafigin üst bolumune baslik ekler
# barh -> bar horizontal yani yatay sutun grafigi olusturur.
plt.xlabel("Şikayet Sayısı") # yatay eksene isim verir
plt.ylabel("Şikayet Kategorisi") # dikey eksene isim verir
plt.gca().invert_yaxis() # en yüksekler en altta olmasın diye sirayi ters cevirir
# plt.gca() get current axes in kısaltması yani aktif olan eksen sistemini getirir.
# .invert_yaxis() y ekseninin sırasını ters çevirir
plt.tight_layout() # grafiğin ogelerinin birbirine girmesini onler.

# 26. kategori grafiginin kayit yolunu olusturma
category_chart_path = (
    graphs_folder / "category_complaints.png"
)
plt.savefig(
    category_chart_path,
    dpi=300,
    bbox_inches="tight"
)
plt.close()

# ----- DURUM GRAFİGİ -----
plt.figure(figsize = (8,5)) # yeni ve bagimsiz bir grafik alani olusturur
plt.bar(
    status_summary["status"],
    status_summary["complaint_count"]
) # dikey sutun grafigi olusturur
plt.title("Şikayet Durumlarına Göre Dağılım")
plt.xlabel("Şikayet Durumu")
plt.ylabel("Şikayet Sayısı")
plt.tight_layout() # yazilarin ve sutunların duzgun yerlesmesini saglar
status_chart_path = (
    graphs_folder / "status_complaints.png"
)
plt.savefig(
    status_chart_path,
    dpi=300,
    bbox_inches="tight"
)
plt.close()
# ----- ONEM SEVİYESİ GRAFİGİ -----
plt.figure(figsize=(7,5))
plt.bar(
    severity_summary["severity_level"],
    severity_summary["complaint_count"]
)
plt.title("Önem Seviyesine Göre Şikayet Dağılımı")
plt.xlabel("Önem Seviyesi")
plt.ylabel("Şikayet Sayısı")
plt.tight_layout() # yazilarin ve sutunların duzgun yerlesmesini saglar
status_chart_path = (
    graphs_folder / "severity_complaints.png"
)
plt.savefig(
    status_chart_path,
    dpi=300,
    bbox_inches="tight"
)
plt.close()

# ----- ARAC MODELİ GRAFİGİ -----
plt.figure(figsize=(10,8))
plt.barh(
    model_summary["model_name"],
    model_summary["complaint_count"]
)
plt.title("Araç Modeline Göre Şikayet Dağılımı")
plt.xlabel("Şikayet Sayısı")
plt.ylabel("Araç Modeli")
plt.gca().invert_yaxis()  # en yüksekler en altta olmasın diye sirayi ters cevirir
# plt.gca() get current axes in kısaltması yani aktif olan eksen sistemini getirir.
# .invert_yaxis() y ekseninin sırasını ters çevirir
plt.tight_layout() # yazilarin ve sutunların duzgun yerlesmesini saglar
model_chart_path = (
    graphs_folder / "model_complaints.png"
)
plt.savefig(
    model_chart_path,
    dpi=300,
    bbox_inches="tight"
)
plt.close()

# ----- AYLIK TREND GRAFİGİ -----
plt.figure(figsize=(11,6))
plt.plot( # cizgi grafik olusturur
    monthly_summary["complaint_month"],
    monthly_summary["complaint_count"],
    marker="o" # her ayin veri noktasini daire seklinde gosterir.
)
plt.title("Aylara Göre Şikayet Eğilimi")
plt.xlabel("Ay")
plt.ylabel("Şikayet Sayısı")
plt.xticks(rotation=45) # x eksenindeki tarih etiketlerini 45 derece dondurur.
# ust uste binmemesi icin

plt.grid(
    axis="y",
    linestyle="--",
    alpha=0.5
) # grafige klavuz cizgileri ekler
# axis = "y" y eksenindeki degerler icin yatay cizgiler olusturur

plt.tight_layout()

monthly_chart_path = (
    graphs_folder / "monthly_complaint_trend.png"
)
plt.savefig(
    monthly_chart_path,
    dpi=300,
    bbox_inches="tight"
)
plt.close()

# ----- CATEGORY PARETO ANALYSIS -----
category_pareto = category_summary.copy() # kopya olustur
total_complaints = (
    category_pareto["complaint_count"].sum()
)
category_pareto["percentage"] = (
    category_pareto["complaint_count"] / total_complaints
    * 100
)
category_pareto["cumulative_percentage"] = (
    category_pareto["percentage"].cumsum() # cumulative sum
)
category_pareto["percentage"] = (
    category_pareto["percentage"].round(2)
) #. dan sonra 2 basamak
category_pareto["cumulative_percentage"]=(
    category_pareto["cumulative_percentage"].round(2)
)
print("\nKategori Pareto analizi:")
print(category_pareto)

# %80 altında kalan kategori sayisini bulma
priority_category_count = (
    (
        category_pareto["cumulative_percentage"]
        < 80
    ).sum()
    +1 # %80 in üzerindegi kategoriyi de dahil eder
)

# Oncelikli kategorileri secme ve yazdirma
priority_categories = category_pareto.head(priority_category_count)
print("\nYaklaşık %80'lik kısmı oluşturan öncelikli kategoriler:")
print(
    priority_categories[
        [
            "category_name",
            "complaint_count",
            "cumulative_percentage"
        ]
    ]
)

# Pareto csv dosyasinin yolunu olusturma ve kaydetme
category_pareto_output_path = (
    output_folder / "category_pareto.csv"
)
category_pareto.to_csv(
    category_pareto_output_path,
    index = False,
    encoding="utf-8-sig"
)

# Category Pareto Graph
fig, ax1 = plt.subplots(
    figsize=(12,7)
)
# fig grafigin tamamını temsil eder
# ax1 grafiğin ilk eksen sistemidir. sol y ekseni ve x ekseni burada bulunur
# plt.sublots Genel bir çerçeve ve o çerçevenin içindeki grafik alanı verir

# Sikayet sayilarini sutun olarak cizme
ax1.bar(
    category_pareto["category_name"],
    category_pareto["complaint_count"]
)
ax1.set_title("Şikayet Kategorileri Pareto Analizi") # grafik basligi
ax1.set_xlabel("Şikayet Kategorisi") # x ekseni basligi
ax1.set_ylabel("Şikayet Sayısı") # Y ekseni basligi

# kategori isimlerini dondurme
ax1.tick_params(
    axis="x",
    rotation = 45 # 45 derece dondur
)

# ikinci Y eksenini olusturma
ax2 = ax1.twinx() # .twinx aynı x eksenini kullanan ikinci bir y ekseni olusturur

# Kumulatif yüzde cizgisini cizme
ax2.plot(
    category_pareto["category_name"],
    category_pareto["cumulative_percentage"],
    marker="o",
    color="gold"
)
ax2.set_ylabel(
    "Kümülatif Yüzde(%)"
)

# sag eksenin sinirlarini belirleme
ax2.set_ylim(
    0,
    110
)

# %80 referans cizgisini ekleme
ax2.axhline( # yatay referans cizgisi
    y=80, # cizgi 80 seviyesinde olur
    linestyle="--",
    color="tomato"
)

# grafik yerlesimini duzenleme
fig.tight_layout()

# pareto grafiginin kayıt yolunu olusturma
category_pareto_chart_path = (
    graphs_folder / "category_pareto.png"
)

# grafigi png olarak kaydetme
fig.savefig(
    category_pareto_chart_path,
    dpi=300,
    bbox_inches="tight"
)

# pareto grafigini kapatma
plt.close(fig)

# --------------------------------------------------
# FAILURE MODE PARETO ANALYSIS
# --------------------------------------------------

failure_mode_pareto = (
    failure_mode_summary
    .sort_values(
        [
            "impact_priority_score",
            "complaint_count",
            "failure_mode_name",
        ],
        ascending = [
            False,
            False,
            True
        ]
    )
    .reset_index(drop=True)
    .copy()
)

# toplam etki öncelik puanını hesaplama

total_failure_mode_priority = (
    failure_mode_pareto[
        "impact_priority_score"
    ].sum()
)

# yüzdeleri hesapla

failure_mode_pareto[
    "priority_percentage"
] = (
    failure_mode_pareto[
        "impact_priority_score"
    ]
    / total_failure_mode_priority
    *100
)

# kümülatif yüzde

failure_mode_pareto[
    "cumulative_priority_percentage"
] = (
    failure_mode_pareto[
        "priority_percentage"
    ].cumsum()
)

# yuvarla

failure_mode_pareto[
    "priority_percentage"
] = (
    failure_mode_pareto[
        "priority_percentage"
    ].round(2)
)

failure_mode_pareto[
    "cumulative_priority_percentage"
] = (
    failure_mode_pareto[
        "cumulative_priority_percentage"
    ].round(2)
)

# yazdır

print(
    "\nArıza türü etki ağırlıklı Pareto analizi:"
)

print(
    failure_mode_pareto
)


# % 80 i belirleme

priority_failure_mode_count = (
    (
        failure_mode_pareto[
            "cumulative_priority_percentage"
        ] < 80
    ).sum()
    + 1
)

# % 80 lik kısmı gösterme

priority_failure_modes = (
    failure_mode_pareto.head(
        priority_failure_mode_count
    )
)

# ekrana yazdır

print(
    "\nEtki önceliğinin yaklaşık %80'ini "
    "oluşturan arıza türleri:"
)

print(
    priority_failure_modes[
        [
            "category_name",
            "failure_mode_name",
            "complaint_count",
            "combined_impact_score",
            "impact_priority_score",
            "cumulative_priority_percentage"
        ]
    ]
)

# csv olarak kaydetme

failure_mode_pareto_output_path = (
    output_folder
    / "failure_mode_pareto.csv"
)

failure_mode_pareto.to_csv(
    failure_mode_pareto_output_path,
    index=False,
    encoding="utf-8-sig"
)

fig, ax1 = plt.subplots(
    figsize=(18, 9)
)

ax1.bar(
    failure_mode_pareto[
        "failure_mode_name"
    ],
    failure_mode_pareto[
        "impact_priority_score"
    ]
)

ax1.set_title(
    "Arıza Türü Etki Ağırlıklı Pareto Analizi"
)

ax1.set_xlabel(
    "Arıza Türü"
)

ax1.set_ylabel(
    "Etki Öncelik Puanı"
)

ax1.tick_params(
    axis="x",
    rotation=80
)

ax2 = ax1.twinx()

ax2.plot(
    failure_mode_pareto[
        "failure_mode_name"
    ],
    failure_mode_pareto[
        "cumulative_priority_percentage"
    ],
    marker="o",
    color = "tomato"
)

ax2.set_ylabel(
    "Kümülatif Öncelik Yüzdesi (%)"
)

ax2.set_ylim(
    0,
    110
)

ax2.axhline(
    y=80,
    linestyle="--",
    color = "orange"
)

fig.tight_layout()

failure_mode_pareto_chart_path = (
    graphs_folder
    / "failure_mode_pareto.png"
)

fig.savefig(
    failure_mode_pareto_chart_path,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

# ----- ROOT CAUSE PARETO ANALYSIS -----

# ||| root cause data |||
root_cause_query = """
SELECT
    c.complaint_id,
    c.complaint_date,

    cc.category_name,

    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score,

    ROUND(
        fm.safety_impact_score * 0.70
        + fm.customer_impact_score * 0.30,
        2
    ) AS combined_impact_score,

    c.severity_level,
    c.status,

    rc.root_cause_name,
    rc.cause_type,
    crc.confidence_score

FROM complaint_root_causes AS crc

JOIN complaints AS c
    ON crc.complaint_id = c.complaint_id

JOIN root_causes AS rc
    ON crc.root_cause_id = rc.root_cause_id

JOIN complaint_categories AS cc
    ON c.category_id = cc.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = c.category_id

ORDER BY
    c.complaint_id,
    crc.confidence_score DESC,
    rc.root_cause_name;
"""

root_causes_df = pd.read_sql_query(
    root_cause_query,
    conn
)

root_causes_df[
    "impact_weighted_confidence"
] = (
    root_causes_df["confidence_score"]
    * root_causes_df["combined_impact_score"]
).round(3)

print("\nİlk 5 kök neden ilişkisi:")
print(root_causes_df.head())

print("\nKök neden veri seti boyutu:")
print(root_causes_df.shape)

# ||| root cause summary |||

root_cause_summary =(
    root_causes_df
    .groupby(
        [
            "root_cause_name",
            "cause_type"
        ],
        as_index = False # gruplama sutununun index yerine normal bir sutun olarak
        # saklanmasini saglar
    )
    .agg( #grupladiginiz her kok neden icin birden fazla hesaplamayi ayni anda yapmanizi
        # saglar
        related_complaint_count = (
            "complaint_id",
            "nunique" # degerlerin bir kez sayilmasini saglar
        ), # iliskili sikayet sayisini unique olarak hesaplar
        average_confidence = (
            "confidence_score",
            "mean"
        ), # ortalama guven puani
        weighted_priority_score = (
            "confidence_score",
            "sum"
        ) # guven agirlikli oncelik puani
    )
    .sort_values(
        "weighted_priority_score",
        ascending=False # buyukten kucuge siralama anlamina gelir
    )
)

# yuvarlama
root_cause_summary["average_confidence"] = (
    root_cause_summary["average_confidence"]
    .round(2)
)
root_cause_summary["weighted_priority_score"] = (
    root_cause_summary["weighted_priority_score"]
    .round(2)
)

# yazdirma
print("\nKök neden özeti:")
print(root_cause_summary)

# --------------------------------------------------
# FAILURE MODE - ROOT CAUSE SUMMARY
# --------------------------------------------------

failure_mode_root_cause_summary = (
    root_causes_df
    .groupby(
        [
            "category_name",
            "failure_mode_name",
            "safety_impact_score",
            "customer_impact_score",
            "combined_impact_score",
            "root_cause_name",
            "cause_type"
        ],
        as_index=False
    )
    .agg(
        related_complaint_count=(
            "complaint_id",
            "nunique"
        ),

        average_confidence=(
            "confidence_score",
            "mean"
        ),

        total_confidence_score=(
            "confidence_score",
            "sum"
        ),

        impact_weighted_root_cause_score=(
            "impact_weighted_confidence",
            "sum"
        ),

        high_severity_count=(
            "severity_level",
            lambda values: (
                values == "Yüksek"
            ).sum()
        ),

        unresolved_count=(
            "status",
            lambda values: (
                values != "Çözüldü"
            ).sum()
        )
    )
)

# yuvarla

failure_mode_root_cause_summary[
    "average_confidence"
] = (
    failure_mode_root_cause_summary[
        "average_confidence"
    ].round(2)
)

failure_mode_root_cause_summary[
    "total_confidence_score"
] = (
    failure_mode_root_cause_summary[
        "total_confidence_score"
    ].round(2)
)

failure_mode_root_cause_summary[
    "impact_weighted_root_cause_score"
] = (
    failure_mode_root_cause_summary[
        "impact_weighted_root_cause_score"
    ].round(2)
)

# sırala
failure_mode_root_cause_summary = (
    failure_mode_root_cause_summary
    .sort_values(
        [
            "impact_weighted_root_cause_score",
            "related_complaint_count",
            "average_confidence",
            "root_cause_name"
        ],
        ascending=[
            False,
            False,
            False,
            True
        ]
    )
    .reset_index(drop=True)
)

# yazdır

print(
    "\nArıza türü ve kök neden özeti:"
)

print(
    failure_mode_root_cause_summary
)

# csv olarak kaydet

failure_mode_root_cause_output_path = (
    output_folder
    / "failure_mode_root_cause_summary.csv"
)

failure_mode_root_cause_summary.to_csv(
    failure_mode_root_cause_output_path,
    index=False,
    encoding="utf-8-sig"
)

# ||| root cause pareto analysis |||

# 1. kok neden pareto tablosunu olustur

# weighted_priority_score verisinin siralanmasi ve pareto analizi icin hazirlanmasi
root_cause_pareto = (
    root_cause_summary
    .sort_values(
        "weighted_priority_score",
        ascending = False,
    )
    .reset_index(drop = True)
    .copy()
)
# .reset_index() sıralamadan sonra indexleri yeniden verir
# drop = True eski indexleri siler onları yeni bir sutunda tutmaz.

total_weighted_priority = (
    root_cause_pareto[
        "weighted_priority_score"
        ].sum()
)

root_cause_pareto["weighted_percentage"] = (
    root_cause_pareto["weighted_priority_score"]
    / total_weighted_priority
    * 100
)

root_cause_pareto["cumulative_weighted_percentage"] =(
    root_cause_pareto["weighted_percentage"]
    .cumsum()
)

# yuvarlama
root_cause_pareto["weighted_percentage"] = (
    root_cause_pareto["weighted_percentage"]
    .round(2)
)

root_cause_pareto["cumulative_weighted_percentage"] = (
    root_cause_pareto["cumulative_weighted_percentage"]
    .round(2)
)
# 1.2 root_cause_count_pareto |||||||||||||||||||||||
root_cause_count_pareto = (
    root_cause_summary
    .sort_values(
        "related_complaint_count",
        ascending = False,
    )
    .reset_index(drop=True)
    .copy()
)
total_count_priority = (
    root_cause_count_pareto[
        "related_complaint_count"
        ].sum()
) # totali bul
root_cause_count_pareto["count_percentage"] =(
    root_cause_count_pareto["related_complaint_count"]
    / total_count_priority
    *100
) # percentage ları hesapla
root_cause_count_pareto["cumulative_count_percentage"]=(
    root_cause_count_pareto["count_percentage"]
    .cumsum()
) # cumulative tabloyu hesaplama

#yuvarlama
root_cause_count_pareto["count_percentage"] =(
    root_cause_count_pareto["count_percentage"]
    .round(2)
)
root_cause_count_pareto["cumulative_count_percentage"] =(
    root_cause_count_pareto["cumulative_count_percentage"]
    .round(2)
)

print("\nKök neden Pareto analizi:")
print(root_cause_pareto)
print("\nKök neden sayı bazlı Pareto analizi:")
print(root_cause_count_pareto)

# 2. yaklasik %80 i olusturan kok nedenleri belirle

priority_root_cause_count = (
    (
        root_cause_pareto[
            "cumulative_weighted_percentage"
            ] < 80
    ).sum()
    +1
)

priority_root_causes = (
    root_cause_pareto.head(priority_root_cause_count)
) # sadece %80 in icindeki onemli verileri gormemizi saglar

print(
    "\nYaklaşık %80'lik ağırlığı oluşturan öncelikli kök nedenler:"
)
print(
    priority_root_causes[
        [
            "root_cause_name",
            "related_complaint_count",
            "weighted_priority_score",
            "cumulative_weighted_percentage"
        ]
    ]
)

#2.2

priority_root_cause_count_by_frequency = (
    (
        root_cause_count_pareto[
            "cumulative_count_percentage"
        ] < 80
    ).sum()
    +1
)
priority_root_causes_by_frequency = (
    root_cause_count_pareto.head(
        priority_root_cause_count_by_frequency
    )
)

print(
   "\nKök neden ilişkilerinin yaklaşık %80'ini oluşturan kök nedenler:"
)
print(
    priority_root_causes_by_frequency[
        [
            "root_cause_name",
            "related_complaint_count",
            "cumulative_count_percentage"
        ]
    ]
)

# 3. Root Cause CSV kayit bolumu (CSV KAYIT)

#root_causes_df kayit
root_causes_output_path = (
    output_folder / "root_causes_for_analysis.csv"
)

root_causes_df.to_csv(
    root_causes_output_path,
    index=False,
    encoding="utf-8-sig"
)

#summary kayit
root_cause_summary_output_path = (
    output_folder / "root_cause_summary.csv"
)
root_cause_summary.to_csv(
    root_cause_summary_output_path,
    index = False, # otomatik index sutunu eklemesini onluyoruz
    encoding="utf-8-sig"
)

#pareto kayit
root_cause_pareto_path = (
    output_folder / "root_cause_pareto.csv"
)

root_cause_pareto.to_csv(
    root_cause_pareto_path,
    index = False,
    encoding = "utf-8-sig"
)
# 3.2

#pareto kayit
root_cause_count_pareto_output_path = (
    output_folder
    / "root_cause_count_pareto.csv"
)

root_cause_count_pareto.to_csv(
    root_cause_count_pareto_output_path,
    index=False,
    encoding="utf-8-sig"
)

# ||| 4. root cause pareto chart |||

fig, ax1 = plt.subplots(
    figsize = (16,8)
)

ax1.bar(
    root_cause_pareto["root_cause_name"],
    root_cause_pareto["weighted_priority_score"]
) # eksenlerin degerlerini cekme

ax1.set_title(
    "Kök Neden Güven Ağırlıklı Pareto Analizi"
)# baslik koyma

ax1.set_xlabel(
    "Kök neden"
) # x ekseni adlandirma

ax1.set_ylabel(
    "Güven Ağırlıklı Öncelik Puanı"
) # y ekseni adlandirma

ax1.tick_params(
    axis = "x",
    rotation = 75
) # x eksenindeki degerleri 75 derece aci ile yazdirma

ax2 = ax1.twinx() # x ekseni aynı y ekseni farkli olacak sekilde bir ikiz olusturur 

ax2.plot(
    root_cause_pareto["root_cause_name"],
    root_cause_pareto["cumulative_weighted_percentage"],
    marker = "o",
    color = "tomato",
    linewidth=2.5,
    markersize= 5,
    markeredgecolor = "black"
) # kümülatif grafigi cizdirir

ax2.set_ylabel(
    "Kümülatif Ağırlıklı yüzde (%)"
) # y2 eksenine adini verir

ax2.set_ylim(
    0,
    110
) # y2 ekseninin sinirlarini belirler

ax2.axhline(
    y=80,
    color="gold",
    linestyle="--",
    linewidth= 1.5
) # y=80 den cizgi ceker %80 lik kismi gormek icin

# grafik yerlesimini duzenleme
fig.tight_layout()

# pareto chart in kaydedilmesi
root_cause_pareto_chart_path = (
    graphs_folder / "root_cause_pareto.png"
)
fig.savefig(
    root_cause_pareto_chart_path,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)


# 4.2 |||||||||||||||||||||

fig, ax1 = plt.subplots(
    figsize = (16,8)
)

ax1.bar(
    root_cause_count_pareto["root_cause_name"],
    root_cause_count_pareto["related_complaint_count"]
) # eksenlerin degerlerini cekme

ax1.set_title(
    "Kök Neden Sayı Bazlı Pareto Analizi"
)# baslik koyma

ax1.set_xlabel(
    "Kök neden"
) # x ekseni adlandirma

ax1.set_ylabel(
    "İlişkili Şikâyet Sayısı"
) # y ekseni adlandirma

ax1.tick_params(
    axis = "x",
    rotation = 75
) # x eksenindeki degerleri 75 derece aci ile yazdirma

ax2 = ax1.twinx() # x ekseni aynı y ekseni farkli olacak sekilde bir ikiz olusturur 

ax2.plot(
    root_cause_count_pareto["root_cause_name"],
    root_cause_count_pareto["cumulative_count_percentage"],
    marker = "o",
    color = "tomato",
    linewidth=2.5,
    markersize= 5,
    markeredgecolor = "black"
) # kümülatif grafigi cizdirir

ax2.set_ylabel(
    "Kümülatif yüzde (%)"
) # y2 eksenine adini verir

ax2.set_ylim(
    0,
    110
) # y2 ekseninin sinirlarini belirler

ax2.axhline(
    y=80,
    color="gold",
    linestyle="--",
    linewidth= 1.5
) # y=80 den cizgi ceker %80 lik kismi gormek icin

# grafik yerlesimini duzenleme
fig.tight_layout()

# pareto chart in kaydedilmesi
root_cause_count_pareto_chart_path = (
    graphs_folder / "root_cause_count_pareto.png"
)
fig.savefig(
    root_cause_count_pareto_chart_path,
    dpi=300,
    bbox_inches="tight"
)

plt.close(fig)

#   Veritabani baglantisinin kapatilmasi
conn.close()

print("\nPython analizi başarıyla tamamlandı.")
print(
    "Analiz dosyaları kaydedildi:",
    output_folder
)
print(
    "Grafikler kaydedildi:",
    graphs_folder
)






