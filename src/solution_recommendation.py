# kutuphaneler

import sqlite3
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

# project paths

project_folder = Path(__file__).resolve().parent.parent

database_path = (
    project_folder
    / "database"
    / "field_complaints.db"
)
output_folder = (
    project_folder
    / "outputs"
)

output_folder.mkdir(exist_ok=True)

graphs_folder = (
    output_folder
    / "graphs"
)
graphs_folder.mkdir(exist_ok=True)

# database connection

conn = sqlite3.connect(database_path)

solution_query = """
SELECT
    c.complaint_id,
    c.complaint_date,
    
    vm.model_name,
    vm.vehicle_type,
    
    cc.category_name,

    fm.failure_mode_id,
    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score,

    c.complaint_description,
    c.severity_level,
    c.status,
    
    rc.root_cause_name,
    rc.cause_type,
    crc.confidence_score,
    
    s.solution_name,
    s.solution_type,
    rcs.effectiveness_score
    
FROM complaints AS c

JOIN vehicle_models AS vm
    ON vm.model_id = c.model_id

JOIN complaint_categories AS cc
    ON cc.category_id = c.category_id

JOIN failure_modes AS fm
    ON fm.failure_mode_id = c.failure_mode_id
    AND fm.category_id = cc.category_id

JOIN complaint_root_causes AS crc
    ON crc.complaint_id = c.complaint_id

JOIN root_causes AS rc
    ON rc.root_cause_id = crc.root_cause_id

JOIN root_cause_solutions AS rcs
    ON rcs.root_cause_id = rc.root_cause_id

JOIN solutions AS s
    ON s.solution_id = rcs.solution_id

ORDER BY
    c.complaint_id,
    crc.confidence_score DESC,
    rcs.effectiveness_score DESC;
"""

# sql i okuma
solution_candidates_df = pd.read_sql_query(
    solution_query,
    conn
)

# degerleri hesaplama
solution_candidates_df["combined_impact_score"] = (
    solution_candidates_df["safety_impact_score"] * 0.70
    +
    solution_candidates_df["customer_impact_score"] * 0.30
).round(2)

solution_candidates_df["recommendation_score"] = (
    solution_candidates_df["confidence_score"]
    * solution_candidates_df["effectiveness_score"]
).round(4)

solution_candidates_df["decision_priority_score"] = (
    solution_candidates_df["recommendation_score"]
    * solution_candidates_df["combined_impact_score"]
)
solution_candidates_df = (
    solution_candidates_df
    .sort_values(
        [
            "complaint_id",
            "recommendation_score",
            "effectiveness_score",
            "confidence_score",
            "solution_name"
        ],
        ascending=[
            True,    # şikâyet numarası küçükten büyüğe
            False,   # öneri puanı büyükten küçüğe
            False,   # etkililik puanı büyükten küçüğe
            False,   # güven puanı büyükten küçüğe
            True     # eşitlik devam ederse çözüm adı alfabetik
        ]
    )
    .reset_index(drop=True)
)
print("\nİlk 10 çözüm adayı:")
print(solution_candidates_df.head(10))

print("\nÇözüm öneri veri seti boyutu:")
print(solution_candidates_df.shape)

print("\nÇözüm öneri verisindeki eksik değerler:")
print(solution_candidates_df.isna().sum())
#.isna() null kontrolü yapar null ise true değilse false degeri alır
# sonrasinda gelen sum ise bu degerleri toplayarak kac null oldugunu bulur

# recommendation ranking
solution_candidates_df["recommendation_rank"] = (
    solution_candidates_df
    .groupby("complaint_id")
    .cumcount() # kümülatif sayar , 0 1 2 3 diye direkt 3 demez
    +1
)

# her sikayetin en iyisini sec

top_recommendations_df = (
    solution_candidates_df[
        solution_candidates_df["recommendation_rank"] == 1
    ] # yalnizca 1 olan kayitlari secme
    .copy()
    .reset_index(drop=True)
)

# decision priority ranking
priority_recommendations_df = (
    top_recommendations_df
    .sort_values(
        [
            "decision_priority_score",
            "recommendation_score",
            "safety_impact_score",
            "complaint_id"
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
priority_recommendations_df[ # sıra numarası olusturma
    "decision_priority_rank"
] = (
    priority_recommendations_df.index
    + 1
)

print(
    priority_recommendations_df[
        [
            "decision_priority_rank",
            "complaint_id",
            "model_name",
            "category_name",
            
            "failure_mode_name",
            "safety_impact_score",
            "customer_impact_score",
            "combined_impact_score",
            
            "severity_level",
            "status",
            
            "root_cause_name",
            "solution_name",
            
            "recommendation_score",
            "decision_priority_score"
        ]
    ].head(10)
)

# sonuc

print("\nHer şikayet için en yüksek puanlı çözüm önerileri:")

print(
    top_recommendations_df[
        [
            "complaint_id",
            "model_name",
            "vehicle_type",
            "category_name",
            
            "failure_mode_name",
            "safety_impact_score",
            "customer_impact_score",
            "combined_impact_score",
            
            "severity_level",
            "status",
            
            "root_cause_name",
            "confidence_score",
            
            "solution_name",
            "solution_type",
            "effectiveness_score",
            
            "recommendation_score",
            "decision_priority_score"
        ]
    ].head(10)
)
recommended_complaint_count = (
    solution_candidates_df["complaint_id"].nunique()
) # önerilen çözümü 1 ler

top_recommendation_count = (
    top_recommendations_df.shape[0] # shape yapıyı gosterır 0 -> satırı 1 -> sutunu
)

print("\nÇözüm adayı bulunan benzersiz şikâyet sayısı:")
print(recommended_complaint_count)

print("\nSeçilen en iyi çözüm sayısı:")
print(top_recommendation_count)

# --------------------------------------------------
# SOLUTION SUMMARY
# --------------------------------------------------

solution_summary = (
    top_recommendations_df
    .groupby(
        [
            "solution_name",
            "solution_type"
        ],
        as_index=False
    )
    .agg(
        recommended_complaint_count=(
            "complaint_id",
            "nunique"
        ),
        average_recommendation_score=(
            "recommendation_score",
            "mean"
        ),
        minimum_recommendation_score=(
            "recommendation_score",
            "min"
        ),
        maximum_recommendation_score=(
            "recommendation_score",
            "max"
        )
    )
    .sort_values(
        [
            "recommended_complaint_count",
            "average_recommendation_score"
        ],
        ascending=[
            False,
            False
        ]
    )
    .reset_index(drop=True)
)

score_columns = [
    "average_recommendation_score",
    "minimum_recommendation_score",
    "maximum_recommendation_score"
]

solution_summary[score_columns] = (
    solution_summary[score_columns]
    .round(4)
)

print("\nÇözüm önerileri özeti:")
print(solution_summary)

print("\nEn sık önerilen ilk 10 çözüm:")
print(
    solution_summary[
        [
            "solution_name",
            "solution_type",
            "recommended_complaint_count",
            "average_recommendation_score"
        ]
    ].head(10)
)

summary_complaint_count = (
    solution_summary[
        "recommended_complaint_count" # 1-120 complaint_id ler
    ].sum()
) # 1 den 120 ye yazdırmak için

top_recommendation_count = (
    top_recommendations_df[
        "complaint_id"
    ].nunique()
) # tum sirayi alir ama unique yaptigi icin gene 1 den 120 ye kadar olan ıdleri teker teker
# saydirir

print("\nÇözüm özetindeki toplam öneri sayısı:")
print(summary_complaint_count)

print("\nEn iyi çözüm seçilen şikâyet sayısı:")
print(top_recommendation_count)

# CSV olarak kaydetme !!!!!!!!!!!!

#solution_candidates_df
solution_candidates_output_path = (
    output_folder / "solution_candidates.csv"
)
solution_candidates_df.to_csv(
    solution_candidates_output_path,
    index=False,
    encoding="utf-8-sig"
)

#top_recommendations_df
top_recommendations_output_path = (
    output_folder / "top_solution_recommendations.csv"
)

top_recommendations_df.to_csv(
    top_recommendations_output_path,
    index=False,
    encoding="utf-8-sig"
)

#solution_summary
solution_summary_output_path = (
    output_folder
    / "solution_summary.csv"
)

solution_summary.to_csv(
    solution_summary_output_path,
    index=False,
    encoding="utf-8-sig"
)

#priority_recommendations_df
priority_recommendations_output_path = (
    output_folder / "priority_solution_recommendations.csv"
)

priority_recommendations_df.to_csv(
    priority_recommendations_output_path,
    index=False,
    encoding="utf-8-sig"
)


# ----- GRAFİKLER -----

# 1111111111111111111111111111
# Top 10 recommended solutions
top_10_solutions = (
    solution_summary
    .head(10)
    .copy()
)

print("\nEn sık önerilen ilk 10 çözüm:")
print(
    top_10_solutions[
        [
            "solution_name",
            "recommended_complaint_count",
            "average_recommendation_score"
        ]
    ]
)

# Top 10 solutions chart
plt.figure(
    figsize=(12,7)
)

plt.barh(
    top_10_solutions["solution_name"], # y ekseni
    top_10_solutions["recommended_complaint_count"] # x ekseni
)

plt.title("En sık görülen 10 Çözüm") # grafik isimlendirme
plt.xlabel("Önerildiği Şikayet Sayısı") # x ekseni isimlendirme
plt.ylabel("Çözüm") # y ekseni isimlendirme

plt.gca().invert_yaxis()

plt.grid(
    axis="x",
    linestyle="--",
    alpha=0.4
)
plt.tight_layout()

# grafigi kaydetme

top_10_solutions_chart_path = (
    graphs_folder
    /"top_10_recommended_solutions.png"
)
plt.savefig(
    top_10_solutions_chart_path,
    dpi=300,
    bbox_inches="tight"
)
plt.close()

# 222222222222222222222222222

#solution_type_summary
solution_type_summary = (
    top_recommendations_df
    .groupby(
        "solution_type",
        as_index=False
    )
    .agg(
        recommended_complaint_count=(
            "complaint_id",
            "nunique"
        ),
        average_recommendation_score=(
            "recommendation_score",
            "mean"
        )
    )
    .sort_values(
        "recommended_complaint_count",
        ascending=False
    )
    .reset_index(drop=True)
)

solution_type_summary[
    "average_recommendation_score"
] = (
    solution_type_summary[
        "average_recommendation_score"
    ]
    .round(4)
)

print("\nÇözüm türlerine göre öneri özeti:")
print(solution_type_summary)

# solution type chart

plt.figure(
    figsize=(10, 6)
)

plt.bar(
    solution_type_summary["solution_type"],
    solution_type_summary[
        "recommended_complaint_count"
    ]
)

plt.title(
    "Çözüm Türlerine Göre Öneri Dağılımı"
)

plt.xlabel(
    "Çözüm Türü"
)

plt.ylabel(
    "Önerildiği Şikâyet Sayısı"
)

plt.xticks(
    rotation=45,
    ha="right"
)

plt.grid(
    axis="y",
    linestyle="--",
    alpha=0.4
)

plt.tight_layout()

solution_type_chart_path = (
    graphs_folder
    / "solution_type_distribution.png"
)

# grafigi kaydet
plt.savefig(
    solution_type_chart_path,
    dpi=300,
    bbox_inches="tight"
)

plt.close()

# cozum turu ozetini kaydet

solution_type_summary_output_path = (
    output_folder
    / "solution_type_summary.csv"
)

solution_type_summary.to_csv(
    solution_type_summary_output_path,
    index=False,
    encoding="utf-8-sig"
)

# database connection kapatma
conn.close()

print(
    "\nÇözüm öneri analizi başarıyla tamamlandı."
)


