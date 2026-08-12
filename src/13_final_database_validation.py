import sqlite3
from pathlib import Path


# --------------------------------------------------
# DATABASE PATH
# --------------------------------------------------

project_folder = Path(__file__).resolve().parent.parent
database_path = project_folder / "database" / "field_complaints.db"

if not database_path.exists():
    raise FileNotFoundError(f"Veritabanı bulunamadı: {database_path}")


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

conn = sqlite3.connect(database_path)
cursor = conn.cursor()
cursor.execute("PRAGMA foreign_keys = ON")


# --------------------------------------------------
# VALIDATION HELPERS
# --------------------------------------------------

validation_results = []


def add_scalar_check(check_name, query, expected_value=0):
    actual_value = cursor.execute(query).fetchone()[0]
    passed = actual_value == expected_value
    validation_results.append(
        (check_name, passed, actual_value, expected_value)
    )


def print_distribution(title, query):
    print(f"\n{title}:")
    for row in cursor.execute(query):
        print("-", " | ".join(str(value) for value in row))


# --------------------------------------------------
# 1) SQLITE / CORE STRUCTURE
# --------------------------------------------------

quick_check_result = cursor.execute(
    "PRAGMA quick_check"
).fetchone()[0]

validation_results.append(
    (
        "SQLite quick_check",
        quick_check_result == "ok",
        quick_check_result,
        "ok",
    )
)

add_scalar_check(
    "Foreign key ihlali",
    "SELECT COUNT(*) FROM pragma_foreign_key_check",
)

add_scalar_check(
    "Şikâyet sayısı 120 değil",
    "SELECT ABS(COUNT(*) - 120) FROM complaints",
)

add_scalar_check(
    "8D vaka sayısı 120 değil",
    "SELECT ABS(COUNT(*) - 120) FROM eight_d_cases",
)

add_scalar_check(
    "Şikâyet başına tam bir 8D vaka yok",
    """
    SELECT COUNT(*)
    FROM complaints c
    LEFT JOIN (
        SELECT complaint_id, COUNT(*) AS case_count
        FROM eight_d_cases
        GROUP BY complaint_id
    ) x
        ON x.complaint_id = c.complaint_id
    WHERE COALESCE(x.case_count, 0) <> 1
    """,
)

add_scalar_check(
    "Vaka başına 8 adım yok",
    """
    SELECT COUNT(*)
    FROM (
        SELECT case_id, COUNT(*) AS step_count
        FROM eight_d_steps
        GROUP BY case_id
        HAVING step_count <> 8
    )
    """,
)


# --------------------------------------------------
# 2) COMPLAINT STATUS -> 8D DISCIPLINE
# Fixed project order:
# Doğrulama Bekliyor -> D1-D3
# İnceleniyor        -> D4-D7
# Çözüldü            -> D8 / Kapatıldı
# --------------------------------------------------

add_scalar_check(
    "Doğrulama Bekliyor vakası D1-D3 dışında",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    JOIN complaints c ON c.complaint_id = e.complaint_id
    WHERE c.status = 'Doğrulama Bekliyor'
      AND e.current_discipline NOT IN ('D1', 'D2', 'D3')
    """,
)

add_scalar_check(
    "İnceleniyor vakası D4-D7 dışında",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    JOIN complaints c ON c.complaint_id = e.complaint_id
    WHERE c.status = 'İnceleniyor'
      AND e.current_discipline NOT IN ('D4', 'D5', 'D6', 'D7')
    """,
)

add_scalar_check(
    "Çözüldü vakası D8/Kapatıldı değil",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    JOIN complaints c ON c.complaint_id = e.complaint_id
    WHERE c.status = 'Çözüldü'
      AND NOT (
          e.current_discipline = 'D8'
          AND e.case_status = 'Kapatıldı'
      )
    """,
)

add_scalar_check(
    "Açık şikâyet kapalı 8D vakasına bağlı",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    JOIN complaints c ON c.complaint_id = e.complaint_id
    WHERE c.status <> 'Çözüldü'
      AND e.case_status = 'Kapatıldı'
    """,
)


# --------------------------------------------------
# 3) DATE CONSISTENCY
# --------------------------------------------------

add_scalar_check(
    "Açık şikâyette resolution_date dolu",
    """
    SELECT COUNT(*)
    FROM complaints
    WHERE status <> 'Çözüldü'
      AND resolution_date IS NOT NULL
    """,
)

add_scalar_check(
    "Çözülen şikâyette resolution_date eksik",
    """
    SELECT COUNT(*)
    FROM complaints
    WHERE status = 'Çözüldü'
      AND resolution_date IS NULL
    """,
)

add_scalar_check(
    "resolution_date complaint_date öncesinde",
    """
    SELECT COUNT(*)
    FROM complaints
    WHERE resolution_date IS NOT NULL
      AND date(resolution_date) < date(complaint_date)
    """,
)

add_scalar_check(
    "last_update_date complaint_date öncesinde",
    """
    SELECT COUNT(*)
    FROM complaints
    WHERE last_update_date IS NOT NULL
      AND date(last_update_date) < date(complaint_date)
    """,
)

add_scalar_check(
    "8D adımı tamamlanma tarihi başlangıçtan önce",
    """
    SELECT COUNT(*)
    FROM eight_d_steps
    WHERE started_date IS NOT NULL
      AND completed_date IS NOT NULL
      AND date(completed_date) < date(started_date)
    """,
)


# --------------------------------------------------
# 4) STEP LIFECYCLE
# --------------------------------------------------

step_order = """
CASE s.discipline_code
    WHEN 'D1' THEN 1
    WHEN 'D2' THEN 2
    WHEN 'D3' THEN 3
    WHEN 'D4' THEN 4
    WHEN 'D5' THEN 5
    WHEN 'D6' THEN 6
    WHEN 'D7' THEN 7
    WHEN 'D8' THEN 8
END
"""

current_order = """
CASE e.current_discipline
    WHEN 'D1' THEN 1
    WHEN 'D2' THEN 2
    WHEN 'D3' THEN 3
    WHEN 'D4' THEN 4
    WHEN 'D5' THEN 5
    WHEN 'D6' THEN 6
    WHEN 'D7' THEN 7
    WHEN 'D8' THEN 8
END
"""

add_scalar_check(
    "Açık vakada mevcut aşamadan sonraki adım başlamış",
    f"""
    SELECT COUNT(*)
    FROM eight_d_steps s
    JOIN eight_d_cases e ON e.case_id = s.case_id
    WHERE e.case_status = 'Devam Ediyor'
      AND ({step_order}) > ({current_order})
      AND s.step_status <> 'Başlanmadı'
    """,
)

add_scalar_check(
    "Açık vakada mevcut aşamadan önceki adım tamamlanmamış",
    f"""
    SELECT COUNT(*)
    FROM eight_d_steps s
    JOIN eight_d_cases e ON e.case_id = s.case_id
    WHERE e.case_status = 'Devam Ediyor'
      AND ({step_order}) < ({current_order})
      AND s.step_status <> 'Tamamlandı'
    """,
)

add_scalar_check(
    "Açık vakada current step Devam Ediyor değil",
    """
    SELECT COUNT(*)
    FROM eight_d_steps s
    JOIN eight_d_cases e ON e.case_id = s.case_id
    WHERE e.case_status = 'Devam Ediyor'
      AND s.discipline_code = e.current_discipline
      AND s.step_status <> 'Devam Ediyor'
    """,
)

add_scalar_check(
    "Kapalı vakada tamamlanmamış adım var",
    """
    SELECT COUNT(*)
    FROM eight_d_steps s
    JOIN eight_d_cases e ON e.case_id = s.case_id
    WHERE e.case_status = 'Kapatıldı'
      AND s.step_status <> 'Tamamlandı'
    """,
)


# --------------------------------------------------
# 5) TEAM / ASSESSMENT / D4
# --------------------------------------------------

add_scalar_check(
    "Vaka başına tam bir takım lideri yok",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            e.case_id,
            SUM(CASE WHEN t.is_team_lead = 1 THEN 1 ELSE 0 END) AS lead_count
        FROM eight_d_cases e
        LEFT JOIN eight_d_team_members t
            ON t.case_id = e.case_id
        GROUP BY e.case_id
        HAVING lead_count <> 1
    )
    """,
)

add_scalar_check(
    "Assessment eksik vaka",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    LEFT JOIN eight_d_assessments a
        ON a.case_id = e.case_id
    WHERE a.case_id IS NULL
    """,
)

add_scalar_check(
    "Bir vakada birden fazla doğrulanmış primary root cause",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            SUM(
                CASE
                    WHEN is_primary_root_cause = 1
                     AND verification_status = 'Doğrulandı'
                    THEN 1 ELSE 0
                END
            ) AS primary_count
        FROM eight_d_root_cause_analysis
        GROUP BY case_id
        HAVING primary_count > 1
    )
    """,
)

add_scalar_check(
    "D5+ vakada doğrulanmış primary root cause eksik",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    WHERE e.current_discipline IN ('D5', 'D6', 'D7', 'D8')
      AND NOT EXISTS (
          SELECT 1
          FROM eight_d_root_cause_analysis r
          WHERE r.case_id = e.case_id
            AND r.verification_status = 'Doğrulandı'
            AND r.is_primary_root_cause = 1
      )
    """,
)


# --------------------------------------------------
# 6) TRIZ V2.2 CONTRADICTION-LEVEL
# --------------------------------------------------

add_scalar_check(
    "TRIZ natural key duplicate",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            root_cause_id,
            contradiction_code,
            principle_id,
            COUNT(*) AS row_count
        FROM eight_d_triz_analysis
        GROUP BY
            case_id,
            root_cause_id,
            contradiction_code,
            principle_id
        HAVING row_count > 1
    )
    """,
)

add_scalar_check(
    "Contradiction başına tam bir PRIMARY yok",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            root_cause_id,
            contradiction_code,
            SUM(selection_status = 'PRIMARY') AS primary_count
        FROM eight_d_triz_analysis
        GROUP BY case_id, root_cause_id, contradiction_code
        HAVING primary_count <> 1
    )
    """,
)

add_scalar_check(
    "Contradiction başına ikiden fazla SUPPORTING",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            root_cause_id,
            contradiction_code,
            SUM(selection_status = 'SUPPORTING') AS supporting_count
        FROM eight_d_triz_analysis
        GROUP BY case_id, root_cause_id, contradiction_code
        HAVING supporting_count > 2
    )
    """,
)

add_scalar_check(
    "TRIZ selection_status / is_selected uyumsuz",
    """
    SELECT COUNT(*)
    FROM eight_d_triz_analysis
    WHERE
        (
            selection_status IN ('PRIMARY', 'SUPPORTING')
            AND is_selected <> 1
        )
        OR
        (
            selection_status = 'CANDIDATE'
            AND is_selected <> 0
        )
    """,
)

add_scalar_check(
    "D5+ vaka TRIZ analizi olmadan ilerlemiş",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    WHERE e.current_discipline IN ('D5', 'D6', 'D7', 'D8')
      AND NOT EXISTS (
          SELECT 1
          FROM eight_d_triz_analysis t
          WHERE t.case_id = e.case_id
      )
    """,
)


# --------------------------------------------------
# 7) TRIZ V2.3 CASE PORTFOLIO
# --------------------------------------------------

add_scalar_check(
    "Case portfolio natural key duplicate",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            root_cause_id,
            principle_id,
            COUNT(*) AS row_count
        FROM eight_d_triz_case_portfolio
        GROUP BY case_id, root_cause_id, principle_id
        HAVING row_count > 1
    )
    """,
)

add_scalar_check(
    "Case başına tam bir CASE_PRIMARY yok",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            SUM(case_selection_status = 'CASE_PRIMARY') AS case_primary_row_count
        FROM eight_d_triz_case_portfolio
        GROUP BY case_id
        HAVING case_primary_row_count <> 1
    )
    """,
)

add_scalar_check(
    "CASE_PRIMARY contradiction PRIMARY desteği almıyor",
    """
    SELECT COUNT(*)
    FROM eight_d_triz_case_portfolio
    WHERE case_selection_status = 'CASE_PRIMARY'
      AND primary_count < 1
    """,
)

add_scalar_check(
    "Case başına ikiden fazla CASE_SUPPORTING",
    """
    SELECT COUNT(*)
    FROM (
        SELECT
            case_id,
            SUM(case_selection_status = 'CASE_SUPPORTING') AS case_supporting_row_count
        FROM eight_d_triz_case_portfolio
        GROUP BY case_id
        HAVING case_supporting_row_count > 2
    )
    """,
)

add_scalar_check(
    "Case portfolio status / is_case_selected uyumsuz",
    """
    SELECT COUNT(*)
    FROM eight_d_triz_case_portfolio
    WHERE
        (
            case_selection_status IN ('CASE_PRIMARY', 'CASE_SUPPORTING')
            AND is_case_selected <> 1
        )
        OR
        (
            case_selection_status = 'CASE_CANDIDATE'
            AND is_case_selected <> 0
        )
    """,
)

add_scalar_check(
    "CASE_PRIMARY en yüksek primary_count değerine sahip değil",
    """
    SELECT COUNT(*)
    FROM eight_d_triz_case_portfolio cp
    WHERE cp.case_selection_status = 'CASE_PRIMARY'
      AND cp.primary_count < (
          SELECT MAX(other.primary_count)
          FROM eight_d_triz_case_portfolio other
          WHERE other.case_id = cp.case_id
            AND other.root_cause_id = cp.root_cause_id
      )
    """,
)

add_scalar_check(
    "Case portfolio coverage hesabı hatalı",
    """
    SELECT COUNT(*)
    FROM eight_d_triz_case_portfolio
    WHERE ABS(
        contradiction_coverage_score
        - CAST(active_contradiction_count AS REAL)
          / total_contradiction_count
    ) > 0.00011
    """,
)


# --------------------------------------------------
# 8) D3 -> D7 ACTION CHAIN
# --------------------------------------------------

add_scalar_check(
    "D3 action sayısı ulaşılan D3 vaka sayısıyla uyumsuz",
    """
    SELECT ABS(
        (SELECT COUNT(*) FROM eight_d_actions WHERE discipline_code = 'D3')
        -
        (SELECT COUNT(*) FROM eight_d_cases
         WHERE current_discipline IN ('D3','D4','D5','D6','D7','D8'))
    )
    """,
)

add_scalar_check(
    "D5 action sayısı ulaşılan D5 vaka sayısıyla uyumsuz",
    """
    SELECT ABS(
        (SELECT COUNT(*) FROM eight_d_actions WHERE discipline_code = 'D5')
        -
        (SELECT COUNT(*) FROM eight_d_cases
         WHERE current_discipline IN ('D5','D6','D7','D8'))
    )
    """,
)

add_scalar_check(
    "D6 action sayısı ulaşılan D6 vaka sayısıyla uyumsuz",
    """
    SELECT ABS(
        (SELECT COUNT(*) FROM eight_d_actions WHERE discipline_code = 'D6')
        -
        (SELECT COUNT(*) FROM eight_d_cases
         WHERE current_discipline IN ('D6','D7','D8'))
    )
    """,
)

add_scalar_check(
    "D7 action sayısı ulaşılan D7 vaka sayısıyla uyumsuz",
    """
    SELECT ABS(
        (SELECT COUNT(*) FROM eight_d_actions WHERE discipline_code = 'D7')
        -
        (SELECT COUNT(*) FROM eight_d_cases
         WHERE current_discipline IN ('D7','D8'))
    )
    """,
)

add_scalar_check(
    "Başarılı D6 var fakat D5 verification başarılı değil",
    """
    SELECT COUNT(*)
    FROM eight_d_actions d6
    JOIN eight_d_actions d5
      ON d5.case_id = d6.case_id
     AND d5.discipline_code = 'D5'
    WHERE d6.discipline_code = 'D6'
      AND d6.verification_status = 'Başarılı'
      AND d5.verification_status <> 'Başarılı'
    """,
)

add_scalar_check(
    "D7 aksiyonu başarılı D6 olmadan oluşturulmuş",
    """
    SELECT COUNT(*)
    FROM eight_d_actions d7
    WHERE d7.discipline_code = 'D7'
      AND NOT EXISTS (
          SELECT 1
          FROM eight_d_actions d6
          WHERE d6.case_id = d7.case_id
            AND d6.discipline_code = 'D6'
            AND d6.verification_status = 'Başarılı'
      )
    """,
)


# --------------------------------------------------
# 9) D8 CLOSURE
# --------------------------------------------------

add_scalar_check(
    "Kapalı D8 vakasında closure_summary eksik",
    """
    SELECT COUNT(*)
    FROM eight_d_cases
    WHERE case_status = 'Kapatıldı'
      AND (closure_summary IS NULL OR trim(closure_summary) = '')
    """,
)

add_scalar_check(
    "Kapalı D8 vakasında team_recognition_note eksik",
    """
    SELECT COUNT(*)
    FROM eight_d_cases
    WHERE case_status = 'Kapatıldı'
      AND (
          team_recognition_note IS NULL
          OR trim(team_recognition_note) = ''
      )
    """,
)

add_scalar_check(
    "Kapalı D8 vakasında tamamlanmış D7 yok",
    """
    SELECT COUNT(*)
    FROM eight_d_cases e
    WHERE e.case_status = 'Kapatıldı'
      AND NOT EXISTS (
          SELECT 1
          FROM eight_d_actions a
          WHERE a.case_id = e.case_id
            AND a.discipline_code = 'D7'
            AND a.action_status = 'Tamamlandı'
      )
    """,
)


# --------------------------------------------------
# RESULTS
# --------------------------------------------------

failed_results = []

print("\n========================================")
print("FINAL DATABASE VALIDATION")
print("========================================")

for (
    check_name,
    passed,
    actual_value,
    expected_value,
) in validation_results:

    status_text = "PASS" if passed else "FAIL"

    print(
        f"[{status_text}] {check_name}: "
        f"{actual_value}"
    )

    if not passed:
        failed_results.append(
            (
                check_name,
                actual_value,
                expected_value,
            )
        )


print("\n----------------------------------------")
print("Kontrol sayısı:", len(validation_results))
print("Başarısız kontrol:", len(failed_results))
print("----------------------------------------")


print_distribution(
    "Şikâyet durum dağılımı",
    """
    SELECT status, COUNT(*)
    FROM complaints
    GROUP BY status
    ORDER BY status
    """,
)

print_distribution(
    "8D mevcut aşama dağılımı",
    """
    SELECT current_discipline, COUNT(*)
    FROM eight_d_cases
    GROUP BY current_discipline
    ORDER BY current_discipline
    """,
)

print_distribution(
    "TRIZ contradiction portfolio",
    """
    SELECT selection_status, COUNT(*)
    FROM eight_d_triz_analysis
    GROUP BY selection_status
    ORDER BY selection_status
    """,
)

print_distribution(
    "TRIZ V2.3 case portfolio",
    """
    SELECT case_selection_status, COUNT(*)
    FROM eight_d_triz_case_portfolio
    GROUP BY case_selection_status
    ORDER BY case_selection_status
    """,
)

print_distribution(
    "8D action dağılımı",
    """
    SELECT discipline_code, COUNT(*)
    FROM eight_d_actions
    GROUP BY discipline_code
    ORDER BY discipline_code
    """,
)


conn.close()


if failed_results:
    raise RuntimeError(
        "Final database validation başarısız. "
        f"Hatalı kontrol sayısı: {len(failed_results)}"
    )


print("\nFINAL DATABASE VALIDATION BAŞARILI.")
