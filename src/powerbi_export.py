# --------------------------------------------------
# KUTUPHANELER
# --------------------------------------------------

from pathlib import Path

import pandas as pd

from project_config import REFERENCE_DATE


# --------------------------------------------------
# PROJE YOLLARI
# --------------------------------------------------

project_folder = Path(__file__).resolve().parent.parent

output_folder = (
    project_folder
    / "outputs"
)


complaints_file_path = (
    output_folder
    / "complaints_for_analysis.csv"
)

recommendations_file_path = (
    output_folder
    / "priority_solution_recommendations.csv"
)


# --------------------------------------------------
# CSV DOSYALARINI OKUMA
# --------------------------------------------------

complaints_df = pd.read_csv(
    complaints_file_path,
    parse_dates=[
        "complaint_date",
        "resolution_date",
        "last_update_date"
    ]
)

priority_recommendations_df = pd.read_csv(
    recommendations_file_path,
    parse_dates=["complaint_date"]
)


print("\nŞikâyet veri seti boyutu:")
print(complaints_df.shape)

print("\nEn iyi çözüm önerileri veri seti boyutu:")
print(priority_recommendations_df.shape)

# --------------------------------------------------
# GEREKLİ ÖNERİ SÜTUNLARINI SEÇME
# --------------------------------------------------

recommendation_columns = [
    "complaint_id",

    "root_cause_name",
    "cause_type",
    "confidence_score",

    "solution_name",
    "solution_type",
    "effectiveness_score",

    "recommendation_score",
    "decision_priority_score",
    "decision_priority_rank"
]

recommendations_for_merge = (
    priority_recommendations_df[
        recommendation_columns
    ]
    .copy()
)

# --------------------------------------------------
# POWER BI ANA TABLOSUNU OLUŞTURMA
# --------------------------------------------------

powerbi_main_df = complaints_df.merge(
    recommendations_for_merge,
    on="complaint_id",
    how="left",
    validate="one_to_one"
)

# kontrol

required_powerbi_columns = [
    "failure_mode_name",
    "safety_impact_score",
    "customer_impact_score",
    "combined_impact_score",
    "recommendation_score",
    "decision_priority_score",
    "decision_priority_rank"
]

missing_powerbi_columns = [
    column_name
    for column_name in required_powerbi_columns
    if column_name not in powerbi_main_df.columns
]

if missing_powerbi_columns:

    raise ValueError(
        "Power BI ana tablosunda gerekli sütunlar eksik: "
        f"{missing_powerbi_columns}"
    )

# --------------------------------------------------
# POWER BI TARİH ALANLARI
# --------------------------------------------------

powerbi_main_df["complaint_year"] = (
    powerbi_main_df["complaint_date"]
    .dt.year
)

powerbi_main_df["complaint_month_number"] = (
    powerbi_main_df["complaint_date"]
    .dt.month
)

powerbi_main_df["complaint_month_start"] = (
    powerbi_main_df["complaint_date"]
    .dt.to_period("M")
    .dt.to_timestamp()
)

powerbi_main_df["resolution_time_days"] = (
    powerbi_main_df["resolution_date"]
    - powerbi_main_df["complaint_date"]
).dt.days.astype("Int64")

reference_date = pd.Timestamp(
    REFERENCE_DATE
)

open_complaint_mask = (
    powerbi_main_df["status"] != "Çözüldü"
)

days_since_update = (
    reference_date
    - powerbi_main_df["last_update_date"]
).dt.days

powerbi_main_df["days_since_last_update"] = (
    days_since_update
    .where(
        open_complaint_mask,
        pd.NA
    )
    .astype("Int64")
)

# --------------------------------------------------
# ÖNERİ DURUMU
# --------------------------------------------------

powerbi_main_df["recommendation_available"] = (
    powerbi_main_df["solution_name"]
    .notna()
    .map(
        {
            True: "Var",
            False: "Yok"
        }
    )
)

# --------------------------------------------------
# VERİ KONTROLLERİ
# --------------------------------------------------

print("\nPower BI ana tablo boyutu:")
print(powerbi_main_df.shape)

print("\nTekrarlanan şikâyet numarası:")
print(
    powerbi_main_df[
        "complaint_id"
    ].duplicated().sum()
)

missing_recommendation_count = (
    powerbi_main_df[
        "solution_name"
    ].isna().sum()
)

print("\nÇözüm önerisi bulunmayan şikâyet sayısı:")
print(missing_recommendation_count)

print("\nPower BI ana tablosundaki eksik değerler:")
print(powerbi_main_df.isna().sum())


# karar öncelik sırası ( decision rank kontrolü )
print("\nKarar öncelik sırası min-max:")

print(
    powerbi_main_df[
        "decision_priority_rank"
    ].min(),
    powerbi_main_df[
        "decision_priority_rank"
    ].max()
)

# tekrarlanan karar öncelik sırası
print("\nTekrarlanan karar öncelik sırası:")

print(
    powerbi_main_df[
        "decision_priority_rank"
    ].duplicated().sum()
)

# etki puanları kontrolü

print("\nEksik arıza türü:")

print(
    powerbi_main_df[
        "failure_mode_name"
    ].isna().sum()
)

print("\nEksik birleşik etki puanı:")

print(
    powerbi_main_df[
        "combined_impact_score"
    ].isna().sum()
)

print("\nEksik karar öncelik puanı:")

print(
    powerbi_main_df[
        "decision_priority_score"
    ].isna().sum()
)


# satır sayısı 120 mi

expected_complaint_count = 120

if len(powerbi_main_df) != expected_complaint_count:

    raise ValueError(
        "Power BI ana tablo satır sayısı hatalı. "
        f"Beklenen: {expected_complaint_count}, "
        f"Mevcut: {len(powerbi_main_df)}"
    )

# --------------------------------------------------
# POWER BI DOSYASINI KAYDETME
# --------------------------------------------------

powerbi_output_path = (
    output_folder
    / "powerbi_main_table.csv"
)

powerbi_main_df.to_csv(
    powerbi_output_path,
    index=False,
    encoding="utf-8-sig"
)

print(
    "\nPower BI ana tablosu başarıyla oluşturuldu:"
)

print(powerbi_output_path)
