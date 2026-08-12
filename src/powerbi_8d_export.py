# --------------------------------------------------
# KUTUPHANELER
# --------------------------------------------------

import sqlite3
from pathlib import Path

import pandas as pd

from project_config import REFERENCE_DATE


# --------------------------------------------------
# PROJE YOLLARI
# --------------------------------------------------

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


# --------------------------------------------------
# TEMEL KONTROLLER
# --------------------------------------------------

if not database_path.exists():
    raise FileNotFoundError(
        f"Veritabanı bulunamadı: {database_path}"
    )

reference_date = pd.Timestamp(REFERENCE_DATE)

DISCIPLINE_ORDER = {
    "D1": 1,
    "D2": 2,
    "D3": 3,
    "D4": 4,
    "D5": 5,
    "D6": 6,
    "D7": 7,
    "D8": 8,
}


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

conn = sqlite3.connect(database_path)


# --------------------------------------------------
# YARDIMCI FONKSIYONLAR
# --------------------------------------------------

def parse_date_columns(df, columns):
    """Var olan tarih sütunlarını pandas datetime tipine dönüştürür."""

    for column_name in columns:
        if column_name in df.columns:
            df[column_name] = pd.to_datetime(
                df[column_name],
                errors="coerce" # NaT yaz ve işleme devam et
            )

    return df


def calculate_elapsed_days(
    start_series,
    end_series,
    status_series=None,
    completed_status="Tamamlandı"
):
    """
    Tamamlanan kayıtlar için bitiş - başlangıç,
    devam eden kayıtlar için referans tarih - başlangıç hesaplar.
    Başlanmamış veya başlangıç tarihi olmayan kayıtlarda boş bırakır.
    """

    result = pd.Series(
        pd.NA,
        index=start_series.index,
        dtype="Int64"
    )

    valid_start = start_series.notna()

    if status_series is None:
        effective_end = end_series.fillna(reference_date)

        result.loc[valid_start] = (
            effective_end.loc[valid_start]
            - start_series.loc[valid_start]
        ).dt.days.astype("Int64")

        return result

    completed_mask = (
        valid_start
        & status_series.eq(completed_status)
        & end_series.notna()
    )

    ongoing_mask = (
        valid_start
        & status_series.ne(completed_status)
    )

    result.loc[completed_mask] = (
        end_series.loc[completed_mask]
        - start_series.loc[completed_mask]
    ).dt.days.astype("Int64")

    result.loc[ongoing_mask] = (
        reference_date
        - start_series.loc[ongoing_mask]
    ).dt.days.astype("Int64")

    return result


def export_csv(df, file_name):
    """Power BI için UTF-8 BOM ile CSV kaydeder."""

    file_path = output_folder / file_name

    df.to_csv(
        file_path,
        index=False,
        encoding="utf-8-sig",
        date_format="%Y-%m-%d"
    )

    print(
        f"{file_name}: "
        f"{len(df)} satır, {len(df.columns)} sütun"
    )


# ==================================================
# 1) POWER BI 8D CASES
# ==================================================

cases_query = """
SELECT
    edc.case_id,
    edc.complaint_id,
    edc.case_open_date,
    edc.current_discipline,
    edc.case_status,
    edc.problem_statement,
    edc.closure_date,
    edc.stage_summary,
    edc.closure_summary,
    edc.team_recognition_note,

    c.complaint_date,
    c.resolution_date,
    c.last_update_date,
    c.complaint_description,
    c.severity_level,
    c.status AS complaint_status,
    c.complaint_source,

    vm.model_name,
    vm.vehicle_type,

    cc.category_name,

    fm.failure_mode_name,
    fm.safety_impact_score,
    fm.customer_impact_score,

    eda.brand_value_score,
    eda.homologation_safety_score,
    eda.vor_function_loss_score,
    eda.delivery_impact_score,
    eda.sales_impact_score,
    eda.cost_score,
    eda.perceived_quality_score,
    eda.frequency_count,
    eda.frequency_score,
    eda.recurrence_count,
    eda.recurrence_status,
    eda.recurrence_score

FROM eight_d_cases edc

JOIN complaints c
    ON edc.complaint_id = c.complaint_id

JOIN vehicle_models vm
    ON c.model_id = vm.model_id

JOIN complaint_categories cc
    ON c.category_id = cc.category_id

JOIN failure_modes fm
    ON c.failure_mode_id = fm.failure_mode_id

LEFT JOIN eight_d_assessments eda
    ON edc.case_id = eda.case_id

ORDER BY edc.case_id
"""

cases_df = pd.read_sql_query(
    cases_query,
    conn
)

cases_df = parse_date_columns(
    cases_df,
    [
        "case_open_date",
        "closure_date",
        "complaint_date",
        "resolution_date",
        "last_update_date",
    ]
)

cases_df["discipline_order"] = (
    cases_df["current_discipline"]
    .map(DISCIPLINE_ORDER)
    .astype("Int64")
)

cases_df["closure_time_days"] = (
    cases_df["closure_date"]
    - cases_df["case_open_date"]
).dt.days.astype("Int64")

cases_df["case_elapsed_days"] = calculate_elapsed_days(
    cases_df["case_open_date"],
    cases_df["closure_date"]
)

cases_df["case_open_month_start"] = (
    cases_df["case_open_date"]
    .dt.to_period("M")
    .dt.to_timestamp()
)

cases_df["closure_month_start"] = (
    cases_df["closure_date"]
    .dt.to_period("M")
    .dt.to_timestamp()
)

cases_df["is_closed"] = (
    cases_df["case_status"]
    .eq("Kapatıldı")
    .map({True: "Evet", False: "Hayır"})
)

# Her 8D vakası tam olarak bir kez bulunmalı.
if cases_df["case_id"].duplicated().any():
    raise ValueError(
        "powerbi_8d_cases içinde tekrarlanan case_id var."
    )

if cases_df["complaint_id"].duplicated().any():
    raise ValueError(
        "Bir şikâyet birden fazla 8D vakasına bağlanmış."
    )


# ==================================================
# 2) POWER BI 8D STEPS
# ==================================================

steps_query = """
SELECT
    eds.case_id,
    edc.complaint_id,
    eds.discipline_code,
    eds.step_status,
    eds.started_date,
    eds.completed_date,
    eds.notes,

    edc.current_discipline,
    edc.case_status,

    c.severity_level,
    c.status AS complaint_status,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name

FROM eight_d_steps eds

JOIN eight_d_cases edc
    ON eds.case_id = edc.case_id

JOIN complaints c
    ON edc.complaint_id = c.complaint_id

JOIN vehicle_models vm
    ON c.model_id = vm.model_id

JOIN complaint_categories cc
    ON c.category_id = cc.category_id

JOIN failure_modes fm
    ON c.failure_mode_id = fm.failure_mode_id

ORDER BY
    eds.case_id,
    eds.discipline_code
"""

steps_df = pd.read_sql_query(
    steps_query,
    conn
)

steps_df = parse_date_columns(
    steps_df,
    [
        "started_date",
        "completed_date",
    ]
)

steps_df["discipline_order"] = (
    steps_df["discipline_code"]
    .map(DISCIPLINE_ORDER)
    .astype("Int64")
)

steps_df["step_duration_days"] = calculate_elapsed_days(
    steps_df["started_date"],
    steps_df["completed_date"],
    steps_df["step_status"]
)

steps_df["is_current_step"] = (
    steps_df["discipline_code"]
    .eq(steps_df["current_discipline"])
    .map({True: "Evet", False: "Hayır"})
)

steps_df["is_completed_step"] = (
    steps_df["step_status"]
    .eq("Tamamlandı")
    .map({True: "Evet", False: "Hayır"})
)

if steps_df.duplicated(
    subset=["case_id", "discipline_code"]
).any():
    raise ValueError(
        "8D adımlarında aynı case_id + discipline_code tekrarlanıyor."
    )


# ==================================================
# 3) POWER BI 8D ACTIONS
# ==================================================

actions_query = """
SELECT
    a.action_id,
    a.case_id,
    edc.complaint_id,
    a.discipline_code,
    a.action_type,
    a.action_description,
    a.owner_role,
    a.planned_date,
    a.completion_date,
    a.action_status,
    a.solution_id,
    s.solution_name,
    s.solution_type,
    a.verification_method,
    a.acceptance_criterion,
    a.verification_status,
    a.verification_note,

    edc.current_discipline,
    edc.case_status,

    c.severity_level,
    c.status AS complaint_status,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name

FROM eight_d_actions a

JOIN eight_d_cases edc
    ON a.case_id = edc.case_id

JOIN complaints c
    ON edc.complaint_id = c.complaint_id

JOIN vehicle_models vm
    ON c.model_id = vm.model_id

JOIN complaint_categories cc
    ON c.category_id = cc.category_id

JOIN failure_modes fm
    ON c.failure_mode_id = fm.failure_mode_id

LEFT JOIN solutions s
    ON a.solution_id = s.solution_id

ORDER BY
    a.case_id,
    a.discipline_code,
    a.action_id
"""

actions_df = pd.read_sql_query(
    actions_query,
    conn
)

actions_df = parse_date_columns(
    actions_df,
    [
        "planned_date",
        "completion_date",
    ]
)

actions_df["discipline_order"] = (
    actions_df["discipline_code"]
    .map(DISCIPLINE_ORDER)
    .astype("Int64")
)

actions_df["action_lead_days"] = calculate_elapsed_days(
    actions_df["planned_date"],
    actions_df["completion_date"],
    actions_df["action_status"]
)

actions_df["is_completed_action"] = (
    actions_df["action_status"]
    .eq("Tamamlandı")
    .map({True: "Evet", False: "Hayır"})
)

if actions_df["action_id"].duplicated().any():
    raise ValueError(
        "powerbi_8d_actions içinde tekrarlanan action_id var."
    )


# ==================================================
# 4) POWER BI ROOT CAUSE ANALYSIS
# ==================================================

root_cause_query = """
SELECT
    rca.analysis_id,
    rca.case_id,
    edc.complaint_id,
    rca.discipline_code,
    rca.root_cause_id,
    rc.root_cause_name,
    rc.cause_type,
    rca.fishbone_branch,
    rca.priority_score,
    rca.verification_status,
    rca.verification_method,
    rca.verification_result,
    rca.verified_date,
    rca.is_primary_root_cause,
    rca.notes,

    edc.current_discipline,
    edc.case_status,

    c.severity_level,
    c.status AS complaint_status,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name

FROM eight_d_root_cause_analysis rca

JOIN eight_d_cases edc
    ON rca.case_id = edc.case_id

JOIN root_causes rc
    ON rca.root_cause_id = rc.root_cause_id

JOIN complaints c
    ON edc.complaint_id = c.complaint_id

JOIN vehicle_models vm
    ON c.model_id = vm.model_id

JOIN complaint_categories cc
    ON c.category_id = cc.category_id

JOIN failure_modes fm
    ON c.failure_mode_id = fm.failure_mode_id

ORDER BY
    rca.case_id,
    rca.analysis_id
"""

root_cause_df = pd.read_sql_query(
    root_cause_query,
    conn
)

root_cause_df = parse_date_columns(
    root_cause_df,
    ["verified_date"]
)

root_cause_df["discipline_order"] = (
    root_cause_df["discipline_code"]
    .map(DISCIPLINE_ORDER)
    .astype("Int64")
)

root_cause_df["primary_root_cause"] = (
    root_cause_df["is_primary_root_cause"]
    .eq(1)
    .map({True: "Evet", False: "Hayır"})
)

if root_cause_df["analysis_id"].duplicated().any():
    raise ValueError(
        "Kök neden analizinde tekrarlanan analysis_id var."
    )


# ==================================================
# 5) POWER BI TRIZ CONTRADICTION-LEVEL ANALYSIS
# ==================================================

triz_query = """
SELECT
    ta.triz_analysis_id,
    ta.case_id,
    edc.complaint_id,
    ta.discipline_code,
    ta.root_cause_id,
    rc.root_cause_name,
    rc.cause_type,
    ta.contradiction_code,
    ta.principle_id,
    tp.principle_number,
    tp.principle_name,
    ta.contradiction_statement,
    ta.improvement_target,
    ta.improving_attribute,
    ta.worsening_attribute,
    ta.harmful_effect,
    ta.matrix_hit_count,
    ta.mapping_count,
    ta.matrix_support_score,
    ta.contradiction_fit,
    ta.contradiction_fit_note,
    ta.root_cause_fit,
    ta.solution_compatibility,
    ta.recurrence_prevention,
    ta.evaluation_source,
    ta.relevance_score,
    ta.principle_rank,
    ta.selection_status,
    ta.is_selected,
    ta.solution_concept,
    ta.source_mappings,
    ta.notes,

    edc.current_discipline,
    edc.case_status,

    c.severity_level,
    c.status AS complaint_status,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name

FROM eight_d_triz_analysis ta

JOIN eight_d_cases edc
    ON ta.case_id = edc.case_id

JOIN root_causes rc
    ON ta.root_cause_id = rc.root_cause_id

JOIN triz_principles tp
    ON ta.principle_id = tp.principle_id

JOIN complaints c
    ON edc.complaint_id = c.complaint_id

JOIN vehicle_models vm
    ON c.model_id = vm.model_id

JOIN complaint_categories cc
    ON c.category_id = cc.category_id

JOIN failure_modes fm
    ON c.failure_mode_id = fm.failure_mode_id

ORDER BY
    ta.case_id,
    ta.root_cause_id,
    ta.contradiction_code,
    ta.principle_rank,
    tp.principle_number
"""

triz_df = pd.read_sql_query(
    triz_query,
    conn
)

triz_df["discipline_order"] = (
    triz_df["discipline_code"]
    .map(DISCIPLINE_ORDER)
    .astype("Int64")
)

triz_df["selected_triz_principle"] = (
    triz_df["is_selected"]
    .eq(1)
    .map({True: "Evet", False: "Hayır"})
)

if triz_df["triz_analysis_id"].duplicated().any():
    raise ValueError(
        "TRIZ analizinde tekrarlanan triz_analysis_id var."
    )

if triz_df.duplicated(
    subset=[
        "case_id",
        "root_cause_id",
        "contradiction_code",
        "principle_id",
    ]
).any():
    raise ValueError(
        "TRIZ analizinde aynı case/root cause/contradiction/principle tekrarlanıyor."
    )


# ==================================================
# 6) POWER BI TRIZ V2.3 CASE-LEVEL PORTFOLIO
# ==================================================

triz_case_portfolio_query = """
SELECT
    cp.case_portfolio_id,
    cp.case_id,
    edc.complaint_id,
    cp.discipline_code,
    cp.root_cause_id,
    rc.root_cause_name,
    rc.cause_type,
    cp.principle_id,
    tp.principle_number,
    tp.principle_name,
    cp.total_contradiction_count,
    cp.principle_contradiction_count,
    cp.active_contradiction_count,
    cp.contradiction_coverage_score,
    cp.primary_count,
    cp.supporting_count,
    cp.candidate_count,
    cp.average_relevance_score,
    cp.max_relevance_score,
    cp.case_rank,
    cp.case_selection_status,
    cp.is_case_selected,
    cp.supported_contradictions,
    cp.portfolio_reason,

    edc.current_discipline,
    edc.case_status,

    c.severity_level,
    c.status AS complaint_status,

    vm.model_name,
    cc.category_name,
    fm.failure_mode_name

FROM eight_d_triz_case_portfolio cp

JOIN eight_d_cases edc
    ON cp.case_id = edc.case_id

JOIN root_causes rc
    ON cp.root_cause_id = rc.root_cause_id

JOIN triz_principles tp
    ON cp.principle_id = tp.principle_id

JOIN complaints c
    ON edc.complaint_id = c.complaint_id

JOIN vehicle_models vm
    ON c.model_id = vm.model_id

JOIN complaint_categories cc
    ON c.category_id = cc.category_id

JOIN failure_modes fm
    ON c.failure_mode_id = fm.failure_mode_id

ORDER BY
    cp.case_id,
    cp.case_rank,
    tp.principle_number
"""

triz_case_portfolio_df = pd.read_sql_query(
    triz_case_portfolio_query,
    conn
)

triz_case_portfolio_df["discipline_order"] = (
    triz_case_portfolio_df["discipline_code"]
    .map(DISCIPLINE_ORDER)
    .astype("Int64")
)

triz_case_portfolio_df["selected_case_triz_principle"] = (
    triz_case_portfolio_df["is_case_selected"]
    .eq(1)
    .map({True: "Evet", False: "Hayır"})
)

if triz_case_portfolio_df["case_portfolio_id"].duplicated().any():
    raise ValueError(
        "TRIZ case portfolio içinde tekrarlanan case_portfolio_id var."
    )

if triz_case_portfolio_df.duplicated(
    subset=["case_id", "root_cause_id", "principle_id"]
).any():
    raise ValueError(
        "TRIZ case portfolio içinde aynı case/root cause/principle tekrarlanıyor."
    )

case_primary_counts = (
    triz_case_portfolio_df[
        triz_case_portfolio_df["case_selection_status"].eq("CASE_PRIMARY")
    ]
    .groupby("case_id")
    .size()
)

if not case_primary_counts.empty and not case_primary_counts.eq(1).all():
    raise ValueError(
        "TRIZ V2.3 case portfolio içinde bazı vakalarda tek CASE_PRIMARY yok."
    )

# --------------------------------------------------
# BAĞLANTIYI KAPATMA
# --------------------------------------------------

conn.close()


# --------------------------------------------------
# VERİ KALİTESİ KONTROLLERİ
# --------------------------------------------------

print("\n------------------------------")
print("POWER BI 8D EXPORT KONTROLLERI")
print("------------------------------")

print("\nToplam 8D vaka:", len(cases_df))
print("Tekrarlanan case_id:", cases_df["case_id"].duplicated().sum())
print("Eksik assessment:", cases_df["frequency_score"].isna().sum())

print("\nToplam 8D adım:", len(steps_df))
print(
    "Vaka başına adım sayısı min-max:",
    steps_df.groupby("case_id").size().min(),
    steps_df.groupby("case_id").size().max()
)

print("\nToplam aksiyon:", len(actions_df))
print("Toplam D4 kök neden analizi:", len(root_cause_df))
print("Toplam TRIZ değerlendirmesi:", len(triz_df))
print(
    "Seçilmiş TRIZ yaklaşımı:",
    int(triz_df["is_selected"].sum())
)
print("Toplam TRIZ case portfolio kaydı:", len(triz_case_portfolio_df))
print(
    "CASE_PRIMARY sayısı:",
    int(
        triz_case_portfolio_df["case_selection_status"]
        .eq("CASE_PRIMARY")
        .sum()
    )
)

print("\n8D mevcut aşama dağılımı:")
print(
    cases_df["current_discipline"]
    .value_counts()
    .sort_index()
)

print("\n8D vaka durumu:")
print(
    cases_df["case_status"]
    .value_counts()
)

print("\nAdım durumları:")
print(
    steps_df.groupby(
        ["discipline_code", "step_status"]
    ).size()
)


# --------------------------------------------------
# CSV EXPORT
# --------------------------------------------------

print("\n------------------------------")
print("CSV DOSYALARI OLUSTURULUYOR")
print("------------------------------")

export_csv(
    cases_df,
    "powerbi_8d_cases.csv"
)

export_csv(
    steps_df,
    "powerbi_8d_steps.csv"
)

export_csv(
    actions_df,
    "powerbi_8d_actions.csv"
)

export_csv(
    root_cause_df,
    "powerbi_8d_root_cause_analysis.csv"
)

export_csv(
    triz_df,
    "powerbi_triz_analysis.csv"
)

export_csv(
    triz_case_portfolio_df,
    "powerbi_triz_case_portfolio.csv"
)


# --------------------------------------------------
# SON KONTROL
# --------------------------------------------------

expected_case_count = 120
expected_step_count = expected_case_count * 8

if len(cases_df) != expected_case_count:
    print(
        "\nUYARI: Beklenen 8D vaka sayısı 120, "
        f"mevcut sayı {len(cases_df)}."
    )

if len(steps_df) != expected_step_count:
    print(
        "\nUYARI: Beklenen 8D adım sayısı 960, "
        f"mevcut sayı {len(steps_df)}."
    )

print("\nPower BI 8D export tamamlandı.")
print("Çıktı klasörü:", output_folder)
